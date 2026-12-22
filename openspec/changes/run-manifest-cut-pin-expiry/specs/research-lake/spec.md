# research-lake Delta

## ADDED Requirements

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
