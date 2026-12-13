# Proposal: Bind Research Lake To The Dataset Contract Its Tests Already Guard

## Why

`openspec/specs/research-lake/spec.md` states seven requirements over sixteen scenarios, and none is
bound: no scenario carries an `- Acceptance:` line, and `research-lake` is not in `BOUND`. The
DuckLake acceptance tests and the research factor job already exercise eleven of the scenarios against
a real catalog, but the spec cannot be refused by any of them, so a clause can lose its test and the
proof stays green.

Five scenarios have no test that observes their THEN. No test reaches a second catalog; no test
checks a replaced day's rows; no test runs two independent transactions that replace partitions at
once; no test shows the runner's losing attempt reading the winner's committed row; and no test
shows that an exhausted runner leaves no row of its work in the dataset. Two clauses are asserted
only by statement inspection: the catalog parameters and the snapshot history's order.

## What Changes

- All sixteen scenarios gain an `- Acceptance:` line naming the test or tests that falsify them;
  every requirement keeps its text unchanged.
- **ADD** six tests:
  - a second SQLite catalog and data directory, reached by the same operations with no source
    change;
  - a replaced day holding exactly the new rows while other days stay unchanged;
  - a row outside the named partitions refused, with the dataset unchanged;
  - two raw transactions replacing different empty partitions of one dataset, of which only one
    commits;
  - the losing runner's second attempt reading the row the winner committed;
  - an exhausted runner leaving no row of its work.
- **STRENGTHEN** the snapshot list test to require the query's version order, and the earlier
  snapshot test to check the listed history is ordered.
- Add `research-lake` to `BOUND` in `tests/unit/repository/test_spec_acceptance.py`.
- **FIX** the acceptance environment: the `ducklake` session creates its SQLite catalog in WAL
  mode. A rollback-journal catalog refuses a commit while another transaction is open, so no test
  can order one commit behind an open transaction; DuckLake names WAL as the mode that allows it.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `research-lake`: every scenario gains an acceptance line naming its tests; no requirement text or
  scenario changes.

## Impact

- `openspec/specs/research-lake/spec.md`: sixteen acceptance lines, no text change.
- `tests/integration/di_effect_data/test_ducklake_dataset.py`: three tests added, one strengthened.
- `tests/integration/di_effect_data/test_ducklake_conflict.py`: three tests added.
- `tests/unit/di_effect_data/io/storage/test_ducklake_storage.py`: one test strengthened.
- `tests/unit/repository/test_spec_acceptance.py`: one entry added to `BOUND`.
- `noxfile.py`: the `ducklake` session creates its SQLite catalog in WAL mode.

Out of scope: changing the DuckLake helpers, the research job, or the catalog schema; the new tests
observe the behaviour that exists and would fail if it changed.
