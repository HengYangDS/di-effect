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
claims, `curated` for exported history and compared values in the facts zone, and `research` for
research-derived data. A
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

Exported history SHALL be written only by the exporter and compared values only with their
verdicts, both into `curated`; raw ODS only by the raw landing and claims only by the claim append,
both into `raw`; research-derived data only by partition replacement into `research`. The exporter,
the raw landing, the claim append and the partition replacement MUST refuse another namespace before
they read or write the catalog.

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

#### Scenario: A claims table outside raw is refused

- **WHEN** a claims table in another namespace is created, appended to or read
- **THEN** the call fails naming the namespace, and the catalog is untouched
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_claims.py::test_a_claims_table_outside_the_raw_namespace_is_refused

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

#### Scenario: Creating a claims table or the verdict log sets the discipline

- **WHEN** a dataset's claims table or the verdict log is created
- **THEN** the catalog's inlining row limit is zero and its expiry is the long global interval
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_claims.py::test_creating_a_claims_table_sets_the_write_discipline,
  tests/unit/di_effect_data/io/storage/lakehouse/test_verdicts.py::test_creating_the_log_sets_the_write_discipline

#### Scenario: A revision appends a manifest row

- **WHEN** an export or a raw landing adds a revision
- **THEN** the manifest holds the earlier revision rows unchanged and one appended row for the new
  revision
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_export.py::test_rows_added_to_a_closed_partition_are_appended_as_a_revision,
  tests/unit/di_effect_data/io/storage/lakehouse/test_landing.py::test_a_new_fingerprint_appends_the_next_revision

### Requirement: The run manifest records the cut

A run manifest MUST record the full cut vector of `(catalog, snapshot_id, commit_ts)`, the
`knowledge_cutoff`, `rules_as_of` and contract version, the read mode, table digests, subject,
actor, policy version and approval id, and MUST be immutable. A table digest MUST be the SHA-256
of the snapshot's sorted `(path, size, row_count)` file list. A recorded cut MUST equal the
manifest item by item; a missing, extra or differing entry MUST be refused.

#### Scenario: A manifest records the cut and digests

- GIVEN a cut over two catalogs, file lists for a table and the run's identity
- WHEN the manifest is built
- THEN it MUST hold the cut vector, the digests and every identity field
- AND its digest MUST NOT depend on the file list order
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_run_manifest.py::test_a_manifest_records_the_cut_digests_and_identity,
  tests/unit/di_effect_data/io/storage/lakehouse/test_run_manifest.py::test_table_digest_is_order_independent_and_changes_with_any_field

#### Scenario: A recorded cut must match the manifest item by item

- GIVEN a manifest and an orchestrator's recorded cut
- WHEN the recorded cut differs in a catalog, a snapshot or a commit time, or names an extra or
  missing catalog
- THEN it MUST be refused
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_run_manifest.py::test_recorded_cut_must_match_the_manifest_item_by_item

#### Scenario: An invalid cut or incomplete manifest is refused

- GIVEN a cut with no entries, a repeated catalog, a negative snapshot id or a naive commit time
- WHEN the cut or manifest is built
- THEN it MUST be refused with a value error
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_run_manifest.py::test_manifest_and_cut_refuse_invalid_input

### Requirement: Pin registry and shared expiry lock

The pin registry MUST be an independent Postgres schema with the columns `run_id`, `catalog`,
`snapshot_id`, `commit_ts`, `pin_class`, `created_at` and `released_at`. A run MUST pin its
catalogs' snapshots when it starts and release them at its end. Pin registration and expiry MUST
take one shared advisory lock; a long reproducibility input MUST materialise its inputs or record
the file-list digest.

#### Scenario: Registering pins takes the shared lock

- GIVEN a manifest with a cut over two catalogs
- WHEN the pins are registered
- THEN the shared advisory lock MUST be taken and one row MUST be inserted per catalog with
  `released_at` null
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_pins.py::test_registering_pins_takes_the_shared_lock_and_inserts_one_row_per_catalog

#### Scenario: Releasing pins sets the release time once

- GIVEN a run's registered pins
- WHEN the run releases them
- THEN `released_at` MUST be set for that run's unreleased rows only
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_pins.py::test_releasing_pins_sets_released_at_once

#### Scenario: An unknown pin class is refused

- GIVEN a pin class outside `run` and `reproducibility`
- WHEN pins are registered
- THEN registration MUST be refused before any statement runs
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_pins.py::test_register_pins_refuses_an_unknown_pin_class

### Requirement: The keep-set expires explicit versions only

The keep-set job MUST take the shared lock, read unreleased pins, list old snapshots, diff them
with the pins, recheck under the lock, expire explicit unpinned snapshot versions only and never
by `older_than`, and write an audit event. It MUST export `(snapshot_id, snapshot_time, changes)`
of each expiring snapshot to a non-expiring audit table, and `changes` MUST name every table the
snapshot changed without leaving a restricted domain. A pinned or newest snapshot MUST NOT expire.

#### Scenario: Unpinned old snapshots expire by explicit version

- GIVEN snapshots older than the keep window and an unpinned catalog
- WHEN the keep-set job runs
- THEN only the unpinned candidates MUST expire, by an explicit `versions` list, and no
  `older_than` argument MUST be passed
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_keep_set.py::test_the_keep_set_expires_unpinned_old_snapshots_by_explicit_version

#### Scenario: A pinned snapshot is kept

- GIVEN an old snapshot pinned by an unreleased pin
- WHEN the keep-set job runs
- THEN that snapshot MUST NOT be expired
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_keep_set.py::test_the_keep_set_keeps_a_pinned_snapshot

#### Scenario: A pin registered before the recheck is honoured

- GIVEN a pin registered after the job's first read of pins
- WHEN the job rechecks under the lock
- THEN that pin's snapshot MUST NOT be expired
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_keep_set.py::test_the_keep_set_rechecks_pins_under_the_lock

#### Scenario: The newest snapshot is never expired

- GIVEN an old newest snapshot and no pins
- WHEN the keep-set job runs
- THEN the newest snapshot MUST NOT be a candidate or expired id, and MUST have no audit row
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_keep_set.py::test_the_keep_set_keeps_the_newest_snapshot

#### Scenario: The audit table keeps every table of changes

- GIVEN an expiring snapshot whose changes record names several table ids
- WHEN the keep-set job runs
- THEN one audit row MUST carry its snapshot id, snapshot time and every changed table by name
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_keep_set.py::test_the_keep_set_exports_changes_for_every_table_to_the_audit_table

### Requirement: Pinned reads fail closed

A pinned read MUST resolve `AT (VERSION => snapshot_id)` per catalog from a `(catalog,
snapshot_id)` pin vector. It MUST fail closed when a pin for a catalog in the vector is missing,
when a snapshot is absent or expired, or when the read is past the reproducibility horizon. A
row-level `as_of` read on an immutable-append table MUST still answer after expiry.

#### Scenario: A missing cross-catalog pin fails closed

- GIVEN a cut over two catalogs and pins for only one of them
- WHEN the pinned read runs
- THEN it MUST fail naming the catalog with no pin and return no rows
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_pins.py::test_a_missing_cross_catalog_pin_fails_closed

#### Scenario: A pinned read past the horizon fails closed

- GIVEN a pin whose commit time is older than the reproducibility horizon
- WHEN the pinned read runs
- THEN it MUST fail closed before reading the catalog
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_pins.py::test_a_pinned_read_past_the_horizon_fails_closed

#### Scenario: A pinned read of an expired snapshot fails closed

- GIVEN a pin whose snapshot is no longer in the catalog
- WHEN the pinned read runs
- THEN it MUST fail closed naming the snapshot id
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_pins.py::test_a_pinned_read_of_an_expired_snapshot_fails_closed

#### Scenario: A pinned read inside the horizon reads its snapshot

- GIVEN a cut and matching unreleased pins inside the horizon
- WHEN the pinned read runs
- THEN each read MUST resolve its catalog's snapshot with `AT (VERSION => snapshot_id)`
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_pins.py::test_a_pinned_read_inside_the_horizon_reads_each_catalog_at_its_snapshot

#### Scenario: Row-level as_of still answers after expiry

- GIVEN an immutable-append claims table and a cutoff in the horizon whose catalog snapshots were
  expired
- WHEN the row-level `as_of` view is read at the cutoff
- THEN it MUST return the rows known at that cutoff
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_keep_set.py::test_row_level_as_of_still_answers_after_expiry

### Requirement: Row-level as_of needs an immutable-append table

Row-level `as_of` MUST hold only on immutable-append tables whose row-level columns are immutable
and whose superseded versions survive compaction and rewrite. A contract whose table is written
by physical UPDATE or DELETE MUST be refused at contract compile unless it declares a derived
table with no row-level `as_of` bounded by the reproducibility horizon. A zipper that appends a
closing version MUST NOT be refused; compliance deletion leaves a tombstone marker.

#### Scenario: A physical update table with row-level as_of is refused

- GIVEN a contract declaring `mutation: physical_update_delete` and a row-level `as_of` read
- WHEN the contract is validated
- THEN it MUST be reported as refused
- Acceptance:
  tests/unit/di_effect_data/contract/test_dataset.py::test_a_physical_update_delete_table_with_row_level_as_of_is_refused

#### Scenario: A derived table without row-level as_of and with a horizon validates

- GIVEN a derived contract with no row-level `as_of` read and a reproducibility horizon
- WHEN the contract is validated
- THEN it MUST report no issues
- Acceptance:
  tests/unit/di_effect_data/contract/test_dataset.py::test_a_derived_table_without_row_level_as_of_and_with_a_horizon_validates

#### Scenario: A derived table without a horizon is refused

- GIVEN a derived contract with no reproducibility horizon
- WHEN the contract is validated
- THEN it MUST be reported as refused
- Acceptance:
  tests/unit/di_effect_data/contract/test_dataset.py::test_a_derived_table_without_a_reproducibility_horizon_is_refused

#### Scenario: An append-only closing-version zipper is not refused

- GIVEN an append contract with a row-level `as_of` read
- WHEN the contract is validated
- THEN it MUST report no issues
- Acceptance:
  tests/unit/di_effect_data/contract/test_dataset.py::test_an_append_only_zipper_with_a_closing_version_is_not_refused

### Requirement: A Checked Write Commits Only On The State Its Check Read

A write that rests on a check SHALL name the tables the check read and the snapshot it read them
at, and SHALL commit only when those tables are the same from that snapshot to the commit. When
one changed, the write MUST fail with an error of its own, leave no row and MUST NOT be tried
again. A commit that changed neither a named table nor a definition in the catalog MUST cost at
most an attempt.

#### Scenario: A change between the check and the write refuses it

- **WHEN** a row of a checked table is inserted, deleted or updated after the check's snapshot, and
  the write then runs
- **THEN** it fails naming the table and the snapshot, its work never ran, and its table is
  unchanged
- Acceptance:
  tests/integration/di_effect_data/test_ducklake_checked_write.py::test_a_change_after_the_check_refuses_the_write

#### Scenario: A change while the write is open refuses it

- **WHEN** another process commits a change to a checked table after the write compared it and
  before the write commits
- **THEN** the write fails with the stale check and leaves no row, while the same write without the
  lock commits
- Acceptance:
  tests/integration/di_effect_data/test_ducklake_checked_write.py::test_a_change_while_the_write_is_open_refuses_it,
  tests/integration/di_effect_data/test_ducklake_checked_write.py::test_a_connections_own_retry_value_does_not_open_the_lock,
  tests/integration/di_effect_data/test_ducklake_checked_write.py::test_without_the_lock_the_same_race_commits_a_stale_write

#### Scenario: Another table's commit costs an attempt

- **WHEN** another process commits to a table the check did not read while the write is open
- **THEN** the write commits once, on its second attempt
- Acceptance:
  tests/integration/di_effect_data/test_ducklake_checked_write.py::test_another_tables_commit_costs_one_attempt

#### Scenario: A state that cannot be compared refuses the write

- **WHEN** a table's definition changed after the check's snapshot, a snapshot since then has
  expired, or the snapshot is not in the catalog
- **THEN** the write fails with the stale check and its work never ran
- Acceptance:
  tests/integration/di_effect_data/test_ducklake_checked_write.py::test_a_changed_definition_refuses_the_write,
  tests/integration/di_effect_data/test_ducklake_checked_write.py::test_an_expired_snapshot_refuses_the_write,
  tests/unit/di_effect_data/io/storage/lakehouse/test_checked_write.py::test_an_incomparable_history_refuses_the_write

#### Scenario: The connection is left as it was

- **WHEN** a checked write ends, or is refused because the connection holds an open transaction
- **THEN** the connection's DuckLake retry setting has its earlier value and scope
- Acceptance:
  tests/integration/di_effect_data/test_ducklake_checked_write.py::test_a_write_on_unchanged_tables_commits,
  tests/integration/di_effect_data/test_ducklake_checked_write.py::test_an_open_transaction_is_refused_and_the_setting_kept

#### Scenario: File maintenance is not a change

- **WHEN** a checked table's files are merged after the check's snapshot
- **THEN** the write commits
- Acceptance:
  tests/integration/di_effect_data/test_ducklake_checked_write.py::test_merging_files_is_not_a_change

### Requirement: Published Verdicts Form One Append-Only Log

Verdicts and the evidence row they name SHALL be published in one commit that rests on every table
the compare read. For each key a new verdict SHALL be later than its last published one and SHALL
supersede exactly it; otherwise the publication MUST fail and leave no row. The same verdicts
published again MUST write nothing. Only a passing compare under its own cutoff's rules SHALL be
published.

#### Scenario: A published compare is the next one's previous verdict

- **WHEN** a passing compare is published and its keys are read at a later cutoff and at an earlier
  one
- **THEN** the later read returns its verdicts in the form the compare takes, the earlier read
  returns none, and the evidence row that they name is stored
- Acceptance:
  tests/integration/di_effect_data/test_ducklake_verdicts.py::test_a_blocked_day_is_corrected_published_and_read_at_both_cutoffs

#### Scenario: A pinned read repeats

- **WHEN** a verdict is published after a snapshot and the log is read at that snapshot
- **THEN** the read returns what the log held then
- Acceptance:
  tests/integration/di_effect_data/test_ducklake_verdicts.py::test_a_pinned_read_does_not_see_a_verdict_published_later

#### Scenario: A rule change is published only with a release

- **WHEN** a new rule names another winner for a published key
- **THEN** the compare judged against the log blocks, and with a named release its verdict is
  published and supersedes the earlier one
- Acceptance:
  tests/integration/di_effect_data/test_ducklake_verdicts.py::test_a_rule_change_needs_a_release_to_be_published

#### Scenario: Publishing again writes nothing

- **WHEN** the same compare is run and published a second time
- **THEN** no row is appended and the publication reports zero
- Acceptance:
  tests/integration/di_effect_data/test_ducklake_verdicts.py::test_publishing_again_writes_nothing

#### Scenario: Changed claims refuse the publication

- **WHEN** a claim is added to a compared table after the compare's snapshot
- **THEN** the publication fails with the stale check and both tables are unchanged
- Acceptance:
  tests/integration/di_effect_data/test_ducklake_verdicts.py::test_changed_claims_refuse_the_publication

#### Scenario: Two publishers of one key leave one verdict

- **WHEN** another process publishes a verdict for the same key while a publication is open
- **THEN** the open one fails with the stale check, and the other process's verdict is the only one
- **AND** when the other process publishes another dataset instead, both are published
- Acceptance:
  tests/integration/di_effect_data/test_ducklake_verdicts.py::test_a_second_publisher_of_the_key_refuses_the_first,
  tests/integration/di_effect_data/test_ducklake_verdicts.py::test_another_datasets_publication_costs_one_attempt

#### Scenario: A publication that would break the order is refused

- **WHEN** the compare did not pass, replays older rules, has a cutoff in the future, was judged
  without the published verdict, is not later than it, or has a stored verdict's id with other
  content
- **THEN** the publication fails naming the cause and both tables are unchanged
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_verdicts.py::test_a_compare_that_did_not_pass_is_not_published,
  tests/unit/di_effect_data/io/storage/lakehouse/test_verdicts.py::test_a_replay_under_older_rules_is_not_published,
  tests/unit/di_effect_data/io/storage/lakehouse/test_verdicts.py::test_a_cutoff_in_the_future_is_refused,
  tests/unit/di_effect_data/io/storage/lakehouse/test_verdicts.py::test_a_compare_judged_without_the_log_is_refused,
  tests/unit/di_effect_data/io/storage/lakehouse/test_verdicts.py::test_a_verdict_not_later_than_the_last_one_is_refused,
  tests/unit/di_effect_data/io/storage/lakehouse/test_verdicts.py::test_a_second_verdict_at_one_cutoff_is_refused,
  tests/unit/di_effect_data/io/storage/lakehouse/test_verdicts.py::test_a_stored_id_with_other_content_is_refused

### Requirement: A Claim Is Stored Once

A dataset's claims SHALL be kept in one append-only table, each under its claim id with the times at
which it first arrived and became known. Appending a stored claim again MUST write nothing, also
when two processes append it at once, and a stored id with other content MUST be refused. Reading
keys MUST return every claim of those keys, corrections included, and every revocation of one of
those claims, as the table stood at the given snapshot.

#### Scenario: Claims are read back as they were built

- **WHEN** vendor claims and a correction without a valid time are appended and their keys are read
- **THEN** every field is equal to the claim that was appended, and the claims of other keys are
  absent
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_claims.py::test_the_claims_of_the_keys_are_read_back_as_they_were_built

#### Scenario: A revocation under another key is read

- **WHEN** a revocation stands under another key than the claim it cancels, and that claim's key is
  read
- **THEN** the revocation is returned with the claim
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_claims.py::test_a_revocation_under_another_key_is_read_with_the_claim_it_cancels

#### Scenario: Landing again adds nothing

- **WHEN** the same claims are appended again with later arrival times
- **THEN** no row is added and the first times are kept
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_claims.py::test_a_claim_that_arrives_again_keeps_its_first_times

#### Scenario: A stored id with other content is refused

- **WHEN** a claim is appended whose id is stored with another payload, alone or beside new claims
- **THEN** the call fails naming the id, and no claim of the call is stored
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_claims.py::test_a_stored_id_with_other_content_is_refused

#### Scenario: Two landings at once store a claim once

- **WHEN** two processes append the same claims and both have staged them before either commits
- **THEN** each claim is stored once
- Acceptance:
  tests/integration/di_effect_data/test_ducklake_claims.py::test_two_landings_at_once_store_each_claim_once

#### Scenario: A pinned read does not see a later claim

- **WHEN** claims are appended after a snapshot and the keys and claims are read at that snapshot
- **THEN** only the earlier keys and claims are returned
- Acceptance:
  tests/integration/di_effect_data/test_ducklake_claims.py::test_a_pinned_read_does_not_see_a_later_claim

### Requirement: A Published Value Commits With Its Verdict

A publication SHALL let its caller write the published values in the transaction of their verdicts.
When that write fails, no verdict MUST be stored; when the verdicts were already published, the write
MUST NOT run.

#### Scenario: A failed write leaves no verdict

- **WHEN** the values' write raises, or the same compare is published a second time
- **THEN** in the first case neither verdict nor evidence is stored, and in the second the write is
  not called
- Acceptance:
  tests/unit/di_effect_data/io/storage/lakehouse/test_verdicts.py::test_a_failed_write_leaves_no_verdict,
  tests/unit/di_effect_data/io/storage/lakehouse/test_verdicts.py::test_a_repeated_publication_does_not_write_again,
  tests/integration/examples/test_daily_compare_job.py::test_a_value_that_cannot_be_written_leaves_no_verdict

### Requirement: The Daily Compare Publishes Each Admitted Day

The daily two-source job SHALL compare each trading day that the claims' keys name, and publish the
winner's values of an admitted day that changed, each with its verdict. A day that is unchanged MUST
write nothing. A day that is blocked, withdraws a published key or raises an error MUST publish
nothing and MUST NOT hold back another day, and the job then fails naming each such day with its
reasons. A value that its column would round MUST be refused.

#### Scenario: The sample day is blocked, corrected and published

- **WHEN** the job runs on the sample day, a correction is appended, and it runs again
- **THEN** the first run fails naming the day and stores no value, and the second stores each key's
  value with the id of its verdict
- **AND** a third run adds no snapshot
- Acceptance:
  tests/integration/examples/test_daily_compare_job.py::test_the_sample_day_is_blocked_corrected_and_published,
  tests/integration/examples/test_daily_compare_job.py::test_dagster_runs_both_steps

#### Scenario: A change appends a revision

- **WHEN** both vendors deliver a new value for a published key, or the arbitration rule or the
  contract has a new version
- **THEN** the next run appends the value once more with a verdict that supersedes the last, and
  earlier values stay readable
- Acceptance:
  tests/integration/examples/test_daily_compare_job.py::test_a_later_delivery_appends_a_revision,
  tests/integration/examples/test_daily_compare_job.py::test_another_rule_or_contract_version_publishes_once_more

#### Scenario: The winner's value is published

- **WHEN** the vendors differ within the threshold and the rule names one of them
- **THEN** the stored value and source are that vendor's
- Acceptance:
  tests/integration/examples/test_daily_compare_job.py::test_the_value_is_the_winners

#### Scenario: A day that is not admitted does not hold back another

- **WHEN** one day's vendors differ, another day's value has more digits than its column, and a third
  day's vendors agree
- **THEN** the job publishes the third day and reports the first as blocked and the second as an error
- Acceptance:
  tests/integration/examples/test_daily_compare_job.py::test_a_day_that_fails_or_is_blocked_does_not_hold_back_another

#### Scenario: A withdrawn key blocks its day

- **WHEN** both vendors delete a published key
- **THEN** the day is blocked naming the key, and the published value stays
- Acceptance:
  tests/integration/examples/test_daily_compare_job.py::test_a_published_key_that_both_vendors_delete_blocks_its_day

#### Scenario: A day whose claims change is compared again

- **WHEN** claims arrive between a day's read and its publication, once or at every read
- **THEN** in the first case the new claims decide what is published, and in the second the day is
  reported as an error after three reads
- Acceptance:
  tests/integration/examples/test_daily_compare_job.py::test_a_day_whose_claims_change_is_read_again,
  tests/integration/examples/test_daily_compare_job.py::test_a_day_that_never_settles_is_reported
