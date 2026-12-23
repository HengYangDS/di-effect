---
subject: di-effect:guides:data-platform:lake-pins-and-expiry
role: reference
state: canonical
relations:
  part_of: README.md
---

# Data Platform - Lake Pins, Run Manifests and Expiry

A pinned read answers at the catalog snapshot a run recorded. The pieces that make that safe are
a cut vector and an immutable run manifest in `io.storage.lakehouse.run_manifest`, a pin registry
and fail-closed pinned read in `io.storage.lakehouse.pins`, and a keep-set expiry job in
`io.storage.lakehouse.keep_set`. The dataset contract refuses a table whose rows are changed by
physical UPDATE or DELETE when it declares a row-level `as_of` read.

## The cut and the run manifest

A `Cut` is one `CutEntry(catalog, snapshot_id, commit_ts)` per catalog, with each catalog named
once. `RunManifest` is frozen and holds `run_id`, `cut`, `knowledge_cutoff`, `rules_as_of`,
`contract_version`, `read_mode`, `table_digests`, `subject`, `actor`, `policy_version` and
`approval_id`; every text field is non-empty and every time is timezone-aware.

`table_digest(files)` takes the snapshot's `(path, size, row_count)` file rows, sorts them by
path and returns the SHA-256 of the `path\tsize\trow_count` lines; the input order does not change
the digest and any field does. `require_recorded_cut(cut, recorded)` checks an orchestrator's
recorded cut item by item and raises `LakeError` for a missing catalog, an extra catalog, or a
different snapshot id or commit time.

```python
from datetime import UTC, datetime
from di_effect_data.io.storage.lakehouse.run_manifest import (
    Cut, CutEntry, RunManifest, TableDigest, table_digest,
)

cut = Cut((CutEntry("facts", 7, datetime(2026, 1, 5, 9, 0, tzinfo=UTC)),))
manifest = RunManifest(
    run_id="run-1",
    cut=cut,
    knowledge_cutoff=datetime(2026, 1, 5, 9, 30, tzinfo=UTC),
    rules_as_of=datetime(2026, 1, 5, 8, 0, tzinfo=UTC),
    contract_version="1.0.0",
    read_mode="pinned",
    table_digests=(TableDigest("facts", "curated.bars", table_digest(files)),),
    subject="owner",
    actor="agent",
    policy_version="policy-1",
    approval_id="approval-1",
)
```

## Pin registry and the shared advisory lock

`REGISTRY_DDL` creates the schema `lake_pin_registry` and its `pin` table with the columns
`run_id`, `catalog`, `snapshot_id`, `commit_ts`, `pin_class`, `created_at` and `released_at`, a
primary key on `(run_id, catalog)` and a `pin_class` check over `PIN_CLASSES` (`run`,
`reproducibility`). The registry is an independent Postgres schema at the catalog's PITR grade;
the module takes a DB-API connection the caller commits.

- `register_pins(connection, manifest, *, pin_class, created_at)` inserts one row per cut entry
  with `released_at` null under the shared lock.
- `release_pins(connection, run_id, *, released_at)` sets `released_at` for that run's unreleased
  rows under the same lock.
- `unreleased_pins(connection)` returns the rows whose `released_at` is null.

Every registration, release and keep-set run takes `REGISTRY_LOCK_KEY` with
`pg_advisory_xact_lock(key)` inside the registry transaction; the caller's commit or rollback
releases the lock, and `ensure_registry` runs inside the locked section.

## The keep-set job

`run_keep_set(lake_connection, registry_connection, *, catalog, alias, now, older_than, actor)`
does one run under the transaction-scoped lock:

1. take the shared lock on the registry connection and create the registry when absent; read
   the unreleased pins and list the lake catalog's snapshots;
2. list the snapshots older than `now - older_than` (the dry-run expiry list), excluding the
   newest snapshot, which DuckLake never expires, and diff them against the pins;
3. recheck the unreleased pins under the lock and diff again, so a pin registered while the job
   ran is honoured;
4. expire the remaining ids by explicit version: `CALL ducklake_expire_snapshots('<alias>',
versions => [...])`, never with `older_than`;
5. re-list the catalog's snapshots and keep the ids that are actually gone;
6. write one row per gone snapshot to `{alias}.main.lake_expiry_audit` with `(snapshot_id,
snapshot_time, changes, expired_at, actor)`. `changes` is the snapshot's record with each
   DuckLake table id replaced by its `schema.table` name from the catalog metadata tables
   `ducklake_table` and `ducklake_schema`, so every changed table is named.

`KeepSetResult(candidates, kept, expired)` reports the dry-run ids, the candidate ids not gone
(pinned or retained), and the ids that are gone. An empty candidate list calls no expiry; the
caller's commit releases the lock.

## Fail-closed pinned reads

`read_pinned(connection, reads, *, cut, pins, now, reproducibility_horizon)` reads each
`PinnedRead(catalog, dataset, alias)` at its catalog's pin and returns a mapping of
`(catalog, dataset)` to the Arrow table. Pass `pins` from `unreleased_pins(registry_connection)`.
It fails closed with `LakeError`, before reading, when:

- a catalog in the cut has no pin in `pins` naming its snapshot (a missing cross-catalog pin);
- a read names a catalog outside the cut;
- a cut entry's commit time is older than the reproducibility horizon from `now`;
- the pinned snapshot is no longer in the catalog, for example after expiry.

`require_pins` and `require_horizon` are the same two checks without a connection. Each read
resolves with `read_ducklake_dataset(..., snapshot=snapshot_id)` (`AT (VERSION => snapshot_id)`).

Row-level `as_of` does not depend on snapshot retention. A table written by appending versions,
including a zipper that appends a closing version with a new `known_from`, keeps its answers
after the keep-set expires the catalog's older snapshots: `as_of_view(claims, as_of=k)` still
answers at a cutoff in the horizon. DR-0059 states the compaction and rewrite invariant (before
and after compaction or rewrite the row-level `as_of` result for every cutoff in the horizon is
identical row by row); this Change states it as the precondition that `mutation: append`
declares and does not run a compaction or rewrite drill.

## Row-level `as_of` in the dataset contract

`validate_dataset_contract` reads two optional fields: `mutation` (`append` by default, or
`physical_update_delete`) and `derived` (false by default). A `physical_update_delete` contract
with a row-level `as_of` read is refused unless it declares `derived: true`, declares no
row-level `as_of` read, and gives `retention.reproducibility_horizon` as non-empty text. An
`append` contract, including a closing-version zipper, validates unchanged. A table without a
`mutation` field is treated as append; a table changed by physical UPDATE or DELETE must say so.
Compliance deletion stays the single exception and leaves a tombstone marker.

## T3 snapshot-scale baseline

T3 bounds how fast the catalog's snapshot table grows. The arithmetic is exact: 200 datasets
committing once a minute is 200 × 60 × 24 = **288,000 snapshots a day**, and 1,000,000 snapshots
arrive in **3.47 days**. The revision record measured a loopback DuckLake catalog at 3,650
snapshots with a 13 ms median commit and at 10,000 snapshots with a 4.3 ms median commit; on this
host on 2026-12-22 (DuckDB 2.0.1, DuckLake extension, SQLite catalog on local disk, one `INSERT`
per snapshot) the median commit was 7.44 ms at 500 snapshots, 7.50 ms at 1,000 and 8.29 ms at
2,000 (result saved in `build/evidence/t3/result.json`). Commit time showed no clear growth with
the snapshot count. At about 8 ms per commit, 288,000 commits take about 38 minutes of commit
time a day; the baseline is a trigger for the second horizon and the second catalog split, not a
capacity limit.
