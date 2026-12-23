# Proposal: Lock a Write to the Snapshot Its Check Read

## Why

DR-0059 (kept by DR-0060) says a check and its write in one transaction give atomicity, not
freshness. The design it records lists six compare checks; five are built, and the sixth, the
check-write snapshot lock, is not. DuckLake refuses a commit only when two transactions change the
same table, so a verdict written to one table commits even when the claims it judged changed in
between. Measured on DuckLake `08089b16dc` with SQLite and Postgres catalogs: an insert, a delete,
an update, an altered column and even a dropped source table, committed while the verdict's
transaction was open, all left a stale verdict committed.

## What Changes

- **Checked write.** `run_checked_write(connection, work, *, tables, snapshot)` runs a write that
  rests on a check. The caller names the tables the check read and the snapshot it read them at.
  The write commits only when those tables are the same from that snapshot to the commit.
- **Stale check.** A table that changed raises `StaleCheckError`, writes nothing and is not
  retried: the caller runs the check again.
- **Commit of its own snapshot only.** During the write DuckLake's own commit retry is off, so a
  commit that arrives first refuses this one, whatever table it changed. The write then compares
  again and tries again.
- **Documentation.** The research-zone guide shows a compare, its verdicts and the checked write.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `research-lake`: adds the requirement `A Checked Write Commits Only On The State Its Check Read`.

## Impact

- New `packages/di-effect-data/src/di_effect_data/io/storage/lakehouse/checked_write.py`; one more
  refusal message in `io/storage/ducklake.py`.
- New `tests/unit/di_effect_data/io/storage/lakehouse/test_checked_write.py` and
  `tests/integration/di_effect_data/test_ducklake_checked_write.py`; `noxfile.py` lists the latter.
- `docs/guides/data-platform/ducklake-research-zone.md`.

No existing writer uses the lock. `run_ducklake_transaction` now also runs again when a caller has
set DuckLake's retry count to 0 and a commit is overtaken; before, it raised. Out of scope: a table of published verdicts, the controlled
writer's lease, tables in a second catalog, and moving the existing writers onto the lock.
