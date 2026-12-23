## ADDED Requirements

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
