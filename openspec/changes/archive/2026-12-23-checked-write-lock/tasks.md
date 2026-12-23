# Tasks

## 1. Checked write

- [x] 1.1 Add `lakehouse/checked_write.py` with `run_checked_write` and `StaleCheckError`. Done
      when a changed table or definition refuses the write before its work runs, and the DuckLake
      setting is restored after success and after failure.
- [x] 1.2 Treat a commit overtaken with no retry allowed as a refused commit in
      `run_ducklake_transaction`. Done when such a commit starts another attempt.
- [x] 1.3 Add unit tests, and integration tests with a competing process, and list the module in
      `noxfile.py`. Done when a change made while the write is open leaves no row, the same
      interleaving without the lock commits, and another table's commit costs one attempt.

## 2. Specification and documentation

- [x] 2.1 Write the `research-lake` delta. Done when
      `openspec validate checked-write-lock --strict` and
      `tests/unit/repository/test_spec_acceptance.py` pass.
- [x] 2.2 Describe the checked write in `docs/guides/data-platform/ducklake-research-zone.md`. Done
      when the guide shows the snapshot, the tables and the answer to a stale check.
