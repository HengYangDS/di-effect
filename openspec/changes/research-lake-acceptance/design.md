# Design: Bind Research Lake To The Dataset Contract Its Tests Already Guard

## Context

The capability owns the research zone's dataset semantics: pinned reads over a snapshot history,
refusal of conflicting writers, columnar files readable without the catalog, schema evolution,
catalog configuration, a retrying runner, and whole-partition replacement. Its implementation is
`packages/di-effect-data/src/di_effect_data/io/storage/ducklake.py`, exercised against a real
DuckLake catalog by the nox `ducklake` session, which creates a SQLite catalog and a data directory
and names both in `DI_EFFECT_DUCKLAKE_CATALOG` and `DI_EFFECT_DUCKLAKE_DATA`.

Eleven scenarios are already observed by tests in that session or by the storage module's unit tests.
This Change binds those and adds the tests for the five unobserved THEN clauses. No product code
changes: the tests assert behaviour that exists, and each mutation below was run to show the test
fails when the behaviour is broken.

## Goals / Non-Goals

Goals:

- Every one of the capability's sixteen scenarios names at least one test that fails when its THEN
  clause is broken.
- No requirement text or scenario changes; the capability gains tests, not new rules.
- `research-lake` joins `BOUND`, so the specification-acceptance check refuses a scenario that loses
  its test.

Non-goals:

- Changing the DuckLake helpers, the research job, or the catalog schema.
- Adding a second catalog backend beyond the SQLite one the acceptance session already uses.
- Proving engine internals, such as DuckLake's conflict protocol; the tests observe the contract
  the capability states.

## The map

| Requirement | Scenario | Tests |
| --- | --- | --- |
| Snapshot-pinned reads | An earlier snapshot is unchanged by a later write | `test_ducklake_dataset.py::test_an_earlier_snapshot_is_unchanged_by_a_later_write`, `test_ducklake_storage.py::test_snapshots_map_rows_to_records` |
| | A snapshot can be named by time | `test_ducklake_dataset.py::test_a_snapshot_can_be_named_by_time` |
| | An unknown snapshot is refused | `test_ducklake_dataset.py::test_an_unknown_snapshot_is_refused` |
| Write conflicts are refused, never silently lost | A concurrent update of the same rows is refused | `test_ducklake_conflict.py::test_a_concurrent_update_of_the_same_rows_is_refused` |
| | A refused transaction leaves no residue | `test_ducklake_conflict.py::test_a_refused_transaction_leaves_no_residue` |
| | Concurrent inserts both survive | `test_ducklake_conflict.py::test_concurrent_inserts_both_survive` |
| Data files outlive the catalog | A file is readable without the catalog | `test_ducklake_dataset.py::test_a_data_file_is_readable_without_the_catalog` |
| | A small dataset has no files | `test_ducklake_dataset.py::test_a_small_dataset_is_held_inside_the_catalog` |
| Schema evolution preserves earlier snapshots | An old snapshot keeps its original columns | `test_ducklake_dataset.py::test_schema_evolution_preserves_an_earlier_snapshot` |
| The catalog is configuration | A second catalog is reachable without a code change | `test_ducklake_dataset.py::test_a_second_catalog_is_reachable_without_a_code_change`, `test_ducklake_storage.py::test_attach_loads_the_extension_and_attaches` |
| A refused commit is retried from a fresh read | The writer that loses a conflict sees the winner's state | `test_ducklake_conflict.py::test_the_losing_runner_reads_the_winners_state_on_retry`, `tests/integration/examples/test_research_factor_job.py::test_two_processes_deriving_the_same_new_day_leave_it_once` |
| | A failure that is not a conflict is not retried | `test_ducklake_storage.py::test_a_failing_work_is_rolled_back_and_not_retried` |
| | Exhausted attempts fail loudly | `test_ducklake_storage.py::test_every_commit_refused_fails_naming_the_attempts`, `test_ducklake_conflict.py::test_an_exhausted_runner_leaves_no_row_of_its_work` |
| Named partitions are replaced whole | A replaced day holds only the new rows | `test_ducklake_dataset.py::test_a_replaced_day_holds_only_the_new_rows` |
| | Overlapping replacements do not both commit | `test_ducklake_conflict.py::test_two_replacements_of_one_dataset_do_not_both_commit` |
| | A row outside the named partitions is refused | `test_ducklake_storage.py::test_replace_refuses_rows_outside_the_named_partitions`, `test_ducklake_dataset.py::test_a_row_outside_the_named_partitions_is_refused` |

## Decisions

### D1 The partition conflict is observed with raw transactions, not through the runner

The requirement says two overlapping replacements must not both commit; the scenario says one commit
succeeds and the other is refused. Through `run_ducklake_transaction` a refusal is not an outcome —
the runner starts a fresh transaction and commits it, so two replacements that overlap in time both
end committed, one on its second attempt. That is the runner working as specified, not the
requirement failing: the refused transaction did not commit. The test therefore uses the same raw
`BEGIN`/`DELETE`+`INSERT`/`COMMIT` child shape as the write-conflict tests, where the refusal is
final. A probe confirmed that two transactions replacing different empty partitions do conflict at
commit under DuckLake, so the scenario is observable without overlapping the same day.

### D2 The losing runner's second read is made visible

The existing job test shows both processes succeeding with attempts `[1, 2]`, but its work derives
from the archive, not from the dataset, so it cannot show the second attempt reading the winner's
row. The new test's work reads a marker count from the dataset, inserts its own marker row, and
rewrites the same seed row the peer rewrites. The rewrite makes the first attempt conflict; the
loser's second attempt reads the winner's marker, and the marker it writes records that count. The
test asserts the two attempts and the recorded counts.

### D3 Exhaustion is proved twice: the message and the dataset

The unit test proves the error names the attempt count, with a stub for the engine. A stub cannot
show that the dataset holds no row of the work, so the integration test orders the commits: the
winning child commits first and leaves a gate file; the losing runner's work inserts a marker and
rewrites the same rows, waits for that gate, then returns, and its commit is refused. The runner
raises naming its attempt count, and the dataset afterwards holds neither the marker nor a half
applied value.

### D4 The second catalog is created by the test

The scenario asks for the same operation against a different catalog and data directory with no
source change. The test creates a second SQLite catalog and its data directory under the test's own
temporary directory and runs attach, write, and read through the module's public functions with the
second values. No host, path, or database name is compiled in; only the arguments differ.

### D5 The snapshot order is asserted where it is written

The history's order comes from the `ORDER BY` in the snapshot query. A read of the engine's rows
cannot prove that clause, because the engine may return them sorted anyway. The list test asserts
the query carries the version order; the earlier-snapshot test asserts the listed history is ordered
at each step it takes.

### D6 The acceptance catalog is created in WAL mode

D3 needs one commit to run while another transaction is open, and a rollback-journal SQLite catalog
refuses exactly that: `TransactionException: … a SQLite catalog cannot commit while another
transaction is open on it`, whether the open transaction has written or only read. The race-shaped
tests have passed because two commits that start together are serialized quickly enough, but an
ordered shape cannot be written at all. DuckLake names `META_JOURNAL_MODE 'WAL'` as the mode that
lets open transactions and a commit run at the same time. The acceptance session owns the catalog,
so it creates it once with that option; the tests keep attaching through the module unchanged. The
option is SQLite-specific and stays in the test environment, not in the product.

## Risks / Trade-offs

- Two-process tests depend on gate files and bounded waits; under heavy load a child could time out.
  The existing conflict tests use the same shape, and each child gets a 120-second bound.
- The second catalog is created under the test's own temporary directory. If the SQLite backend
  stopped being available in the acceptance session, the test would fail to attach; that failure is
  the honest signal, not a reason to fall back to a compiled path.
- Through the runner, two overlapping replacements each commit on a second attempt, so a test written
  through the runner would not falsify the "at once" clause. The raw-transaction shape is therefore
  load-bearing (D1).
- The new integration tests run only in the acceptance session, which the proof runs; the unit tree
  alone would skip them.

## What is not asserted

Two clauses are carried by their scenarios rather than asserted on their own. "A read pinned to a
snapshot is unaffected by any write made after it" is asserted as the earlier snapshot's values
after a later write. The "declared directory" of a data file is the `DATA_PATH` given at attach;
the file test derives the directory from that path and the catalog's layout, then reads the file
with a plain connection that never receives the catalog string.

## Mutation plan

Each mutation is applied alone and reverted; the test named for it must fail.

- Drop the `AT (VERSION => …)` clause from the pinned read.
- Drop the `TIMESTAMP` clause from the time pin.
- Accept a snapshot identifier the engine rejects by swallowing the error.
- Return a commit refused for a conflict as if it had committed (runner retries once too often and
  reports success).
- Retry work that raised, instead of rolling back.
- Replace the partition delete with an insert only.
- Skip the check that rejects a row outside the named partitions.
- Write the second catalog's attach from a compiled constant instead of the argument.
- Remove the `ORDER BY snapshot_id` from the snapshot query.
- Make `replace_ducklake_partitions` use a single `DELETE` without the following insert.
