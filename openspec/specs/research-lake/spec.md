# research-lake Specification

## Purpose

Define the research zone's dataset contract: what a research dataset promises about its history, its
concurrent writers, and its files, so that a backtest can pin the exact state it ran on and two
overlapping jobs cannot produce one plausible wrong answer.

## Requirements

### Requirement: Snapshot-pinned reads

A research dataset SHALL expose an ordered history of snapshots, and a read SHALL resolve either the
current snapshot or a named earlier one. A read pinned to a snapshot MUST return the state as of
that snapshot, unaffected by any write made after it.

#### Scenario: An earlier snapshot is unchanged by a later write

- **WHEN** a dataset is written, then updated, and then read pinned to the first snapshot
- **THEN** the read returns the values as of the first write, not the updated values
- Acceptance:
  tests/integration/di_effect_data/test_ducklake_dataset.py::test_an_earlier_snapshot_is_unchanged_by_a_later_write,
  tests/unit/di_effect_data/io/storage/test_ducklake_storage.py::test_snapshots_map_rows_to_records

#### Scenario: A snapshot can be named by time

- **WHEN** a caller pins a read to the wall-clock time recorded for a snapshot
- **THEN** the read resolves the same state as pinning that snapshot by its identifier
- Acceptance:
  tests/integration/di_effect_data/test_ducklake_dataset.py::test_a_snapshot_can_be_named_by_time

#### Scenario: An unknown snapshot is refused

- **WHEN** a read pins a snapshot identifier that the dataset does not have
- **THEN** the read fails with an error naming the identifier, and returns no rows
- Acceptance:
  tests/integration/di_effect_data/test_ducklake_dataset.py::test_an_unknown_snapshot_is_refused

### Requirement: Write conflicts are refused, never silently lost

When two writers modify the same dataset concurrently, at most one SHALL commit. The other MUST fail
with an error that names the conflict, and MUST leave the dataset exactly as the successful writer
left it, with no partially applied rows.

#### Scenario: A concurrent update of the same rows is refused

- **WHEN** two independent processes each open a transaction that rewrites the same rows and both
  attempt to commit
- **THEN** one commit succeeds, the other fails with a conflict error, and every row shows the
  successful writer's values
- Acceptance:
  tests/integration/di_effect_data/test_ducklake_conflict.py::test_a_concurrent_update_of_the_same_rows_is_refused

#### Scenario: A refused transaction leaves no residue

- **WHEN** a transaction is refused at commit
- **THEN** the dataset's row count and snapshot count are unchanged by that transaction
- Acceptance:
  tests/integration/di_effect_data/test_ducklake_conflict.py::test_a_refused_transaction_leaves_no_residue

#### Scenario: Concurrent inserts both survive

- **WHEN** two independent processes each insert distinct rows and both commit
- **THEN** both rows are present, because an insert adds state rather than rewriting it
- Acceptance:
  tests/integration/di_effect_data/test_ducklake_conflict.py::test_concurrent_inserts_both_survive

### Requirement: Data files outlive the catalog

A dataset's data SHALL be stored as ordinary columnar files in a declared directory, readable by an
engine that knows nothing of the catalog. A reader MUST NOT infer a dataset's row count from the
number or presence of those files, because a small dataset may be held inside the catalog itself.

#### Scenario: A file is readable without the catalog

- **WHEN** a dataset large enough to be written as files is read directly from its declared
  directory by an engine given only the file path
- **THEN** the rows are returned without consulting the catalog
- Acceptance:
  tests/integration/di_effect_data/test_ducklake_dataset.py::test_a_data_file_is_readable_without_the_catalog

#### Scenario: A small dataset has no files

- **WHEN** a dataset small enough to be held inside the catalog is inspected
- **THEN** it has no data files, and its rows are still readable through the catalog
- Acceptance:
  tests/integration/di_effect_data/test_ducklake_dataset.py::test_a_small_dataset_is_held_inside_the_catalog

### Requirement: Schema evolution preserves earlier snapshots

Adding a column to a dataset SHALL leave every earlier snapshot readable with the schema it had when
it was written.

#### Scenario: An old snapshot keeps its original columns

- **WHEN** a column is added and a read is pinned to a snapshot taken before the addition
- **THEN** the read succeeds and does not expose the added column as a value
- Acceptance:
  tests/integration/di_effect_data/test_ducklake_dataset.py::test_schema_evolution_preserves_an_earlier_snapshot

### Requirement: The catalog is configuration

The catalog connection, the data directory and the dataset name SHALL be supplied by configuration.
No host, path, database name or credential may be compiled into the behaviour.

#### Scenario: A second catalog is reachable without a code change

- **WHEN** the same operation runs against a dataset parameterised with a different catalog and data
  directory
- **THEN** it succeeds against that catalog, with no source change
- Acceptance:
  tests/integration/di_effect_data/test_ducklake_dataset.py::test_a_second_catalog_is_reachable_without_a_code_change,
  tests/unit/di_effect_data/io/storage/test_ducklake_storage.py::test_attach_loads_the_extension_and_attaches

### Requirement: A refused commit is retried from a fresh read

The research zone SHALL offer a runner that executes a caller's reads and writes in one transaction
and, when the commit is refused for a conflict, executes them again from the start in a new
transaction, up to a stated number of attempts. Any other failure MUST roll back and propagate at
once, and a run whose every commit is refused MUST fail naming the number of attempts.

#### Scenario: The writer that loses a conflict sees the winner's state

- **WHEN** two processes each run a read-and-write through the runner that replaces the same record,
  and both reach their commit together
- **THEN** both succeed, one of them on its second attempt, and that attempt reads the rows the
  other committed
- Acceptance:
  tests/integration/di_effect_data/test_ducklake_conflict.py::test_the_losing_runner_reads_the_winners_state_on_retry,
  tests/integration/examples/test_research_factor_job.py::test_two_processes_deriving_the_same_new_day_leave_it_once

#### Scenario: A failure that is not a conflict is not retried

- **WHEN** the caller's work raises an error
- **THEN** the transaction is rolled back, the work ran once, and the error reaches the caller
  unchanged
- Acceptance:
  tests/unit/di_effect_data/io/storage/test_ducklake_storage.py::test_a_failing_work_is_rolled_back_and_not_retried

#### Scenario: Exhausted attempts fail loudly

- **WHEN** every commit the runner attempts is refused for a conflict
- **THEN** it fails naming the number of attempts, and the dataset holds no row of the work
- Acceptance:
  tests/unit/di_effect_data/io/storage/test_ducklake_storage.py::test_every_commit_refused_fails_naming_the_attempts,
  tests/integration/di_effect_data/test_ducklake_conflict.py::test_an_exhausted_runner_leaves_no_row_of_its_work

### Requirement: Named partitions are replaced whole

Replacing partitions SHALL make the rows whose partition column holds one of the named values
exactly the given rows, and leave every other row as it was. It MUST refuse, before writing
anything, given rows whose partition value is not among the named values. Two transactions that
replace partitions of one dataset at once MUST NOT both commit.

#### Scenario: A replaced day holds only the new rows

- **WHEN** a day that holds rows is replaced with new rows inside a transaction
- **THEN** that day holds exactly the new rows, and every other day is unchanged
- Acceptance:
  tests/integration/di_effect_data/test_ducklake_dataset.py::test_a_replaced_day_holds_only_the_new_rows

#### Scenario: Overlapping replacements do not both commit

- **WHEN** two transactions each replace a partition of the same dataset, also one that holds no row
  yet, and both reach their commit together
- **THEN** one commit succeeds and the other is refused for a conflict
- Acceptance:
  tests/integration/di_effect_data/test_ducklake_conflict.py::test_two_replacements_of_one_dataset_do_not_both_commit

#### Scenario: A row outside the named partitions is refused

- **WHEN** the given rows include a day that was not named
- **THEN** the call fails naming the partition column, and the dataset is unchanged
- Acceptance:
  tests/unit/di_effect_data/io/storage/test_ducklake_storage.py::test_replace_refuses_rows_outside_the_named_partitions,
  tests/integration/di_effect_data/test_ducklake_dataset.py::test_a_row_outside_the_named_partitions_is_refused

### Requirement: Lake tables live in policy namespaces

A lake table SHALL be declared in one of the closed set of namespaces: `raw` for ODS landing and
`curated` for exported history in the facts zone, and `research` for research-derived data. A
declaration MUST name its namespace from that set, and its table is created in that namespace's
schema. A namespace is not an authorization or retention boundary; the catalog is.

#### Scenario: A declared namespace outside the set is refused

- **WHEN** a lake table declaration names a namespace other than `raw`, `curated` or `research`
- **THEN** the declaration fails naming the namespace
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_dataset.py::test_a_namespace_outside_the_set_is_refused

#### Scenario: An exported table is created in the curated namespace

- **WHEN** an exported table is written for the first time
- **THEN** its namespace schema is created when absent, and the table is created in that schema
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_export.py::test_an_exported_table_is_created_in_the_curated_namespace

#### Scenario: A raw table is created in the raw namespace

- **WHEN** a raw ODS table is landed for the first time
- **THEN** its namespace schema is created when absent, and the table is created in that schema
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_landing.py::test_a_raw_table_is_created_in_the_raw_namespace

#### Scenario: A research table is created in the research namespace

- **WHEN** a research-derived table is written for the first time
- **THEN** its namespace schema is created when absent, and the table is created in that schema
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_research.py::test_a_research_table_is_created_in_the_research_namespace

### Requirement: Each table has one writer

Exported history SHALL be written only by the exporter into a `curated` declaration, raw ODS only
by the raw landing into a `raw` declaration, and research-derived data only by partition
replacement into a `research` declaration. Each writer MUST refuse a declaration in another
namespace before it reads or writes the catalog.

#### Scenario: The exporter refuses a table outside curated

- **WHEN** the exporter is given a declaration in another namespace
- **THEN** it fails naming the namespace, and the catalog is untouched
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_export.py::test_an_export_outside_the_curated_namespace_is_refused

#### Scenario: The raw landing refuses a table outside raw

- **WHEN** the raw landing is given a declaration in another namespace
- **THEN** it fails naming the namespace, and the catalog is untouched
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_landing.py::test_a_raw_landing_outside_the_raw_namespace_is_refused

#### Scenario: Research replacement refuses a table outside research

- **WHEN** research partition replacement is given a declaration in another namespace
- **THEN** it fails naming the namespace, and the catalog is untouched
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_research.py::test_a_research_replacement_outside_the_research_namespace_is_refused

### Requirement: Raw ODS landing is idempotent per source fingerprint

The raw landing SHALL take one day's rows and the fingerprint of the landed source object, and in
one DuckLake transaction replace that day's partition and append a manifest revision carrying the
row count and the fingerprint. A landing whose fingerprint equals the latest revision's MUST
write nothing; a new fingerprint MUST append the next revision. Rows outside the day, no rows, or
an empty fingerprint MUST be refused.

#### Scenario: A day lands with its fingerprint

- **WHEN** a source object's rows for a day are landed
- **THEN** the raw table holds those rows and the manifest lists revision 1 with the row count and
  the fingerprint
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_landing.py::test_a_day_lands_with_its_fingerprint,
  tests/integration/di_effect_data/test_ducklake_lakehouse.py::test_a_raw_day_lands_once_per_fingerprint

#### Scenario: A repeated fingerprint writes nothing

- **WHEN** the object with the latest revision's fingerprint is landed again
- **THEN** no row is written, no manifest revision is added, and the day is unchanged
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_landing.py::test_a_repeated_fingerprint_writes_nothing

#### Scenario: A new fingerprint appends the next revision and replaces the day

- **WHEN** an object with a new fingerprint is landed for a day that has a revision
- **THEN** the day holds only the new rows and the manifest lists the next revision with the new
  row count and fingerprint
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_landing.py::test_a_new_fingerprint_appends_the_next_revision

#### Scenario: Invalid rows or a missing fingerprint are refused

- **WHEN** the landed rows include another day or no row, or the fingerprint is empty
- **THEN** the call fails and nothing is written
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_landing.py::test_rows_outside_the_day_are_refused,
  tests/unit/di_effect_data/io/storage/lakehouse/test_landing.py::test_an_empty_day_or_fingerprint_is_refused

#### Scenario: Two landings of one object leave it once

- **WHEN** two processes land the same new fingerprint for one day at once
- **THEN** the day holds the object's rows once and the manifest lists one revision for it
- Acceptance:
  tests/integration/di_effect_data/test_ducklake_lakehouse.py::test_two_landings_of_one_object_leave_it_once

### Requirement: The lake write discipline is set before every write

Before a lake writer commits, the catalog SHALL have row inlining off and expiry set to a long
global interval, because DuckLake has no per-table expiry. Every export or raw landing revision
MUST be recorded as an appended row of its table's manifest, so a snapshot's id is the cursor and
the backtrace pin.

#### Scenario: A writer sets inlining off and a long expiry

- **WHEN** the exporter, the raw landing or the research replacement writes a day
- **THEN** the catalog's inlining row limit is zero and its expiry is the long global interval
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_export.py::test_the_export_sets_the_catalog_options_and_partitions_the_table_once,
  tests/unit/di_effect_data/io/storage/lakehouse/test_landing.py::test_the_landing_sets_the_write_discipline,
  tests/unit/di_effect_data/io/storage/lakehouse/test_research.py::test_the_research_writer_sets_the_write_discipline

#### Scenario: A revision appends a manifest row

- **WHEN** an export or a raw landing adds a revision
- **THEN** the manifest holds the earlier revision rows unchanged and one appended row for the new
  revision
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_export.py::test_rows_added_to_a_closed_partition_are_appended_as_a_revision,
  tests/unit/di_effect_data/io/storage/lakehouse/test_landing.py::test_a_new_fingerprint_appends_the_next_revision
