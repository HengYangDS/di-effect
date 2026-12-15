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
