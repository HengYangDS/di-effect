# Proposal: Run Manifest, Cut, Pin Registry and Expiry

## Why

DR-0059's Change sequence makes "Run manifest, cut, pin and expiry" the step after the domain and
contract: a run records an immutable manifest of the cut it read, a pin registry holds the
catalog snapshots a run pinned, a keep-set job expires only unpinned snapshots under a shared
lock, and a pinned read fails closed when its pin or snapshot is gone. Its acceptance is that a
pinned read of an expired snapshot fails, a row-level `as_of` read still answers, and a missing
cross-catalog pin fails. The repository has the DuckLake adapter, the lakehouse writers and the
claims zipper, but no cut vector, no run manifest, no pin registry, no keep-set job, no
fail-closed pinned read, and a dataset contract does not refuse a table written by physical
UPDATE or DELETE that declares a row-level `as_of` read. No T3 snapshot-scale baseline is
recorded.

## What Changes

- Add `di_effect_data.io.storage.lakehouse.run_manifest`: the `(catalog, snapshot_id, commit_ts)`
  cut vector `Cut` and `CutEntry`, the immutable `RunManifest` with its knowledge cutoff, rules
  time, contract version, read mode, table digests, subject, actor, policy version and approval
  id, the SHA-256 digest of a snapshot's sorted `(path, size, row_count)` file list, and the check
  that an orchestrator's recorded cut equals the manifest item by item.
- Add `di_effect_data.io.storage.lakehouse.pins`: the pin registry schema (`run_id`, `catalog`,
  `snapshot_id`, `commit_ts`, `pin_class`, `created_at`, `released_at`), pin registration and
  release under one shared Postgres advisory lock, and the fail-closed pinned read over a
  `(catalog, snapshot_id)` pin vector that refuses a missing cross-catalog pin, an absent or
  expired snapshot and a read past the reproducibility horizon.
- Add `di_effect_data.io.storage.lakehouse.keep_set`: the keep-set job that takes the shared lock,
  reads unreleased pins, computes a dry-run expiry list, diffs it against the pins, rechecks under
  the lock, expires explicit snapshot versions only and never by `older_than`, writes an audit
  event, and exports `(snapshot_id, snapshot_time, changes)` to a non-expiring audit table.
- Extend `di_effect_data.contract.dataset` so a contract whose table is written by physical
  UPDATE or DELETE is refused when it declares a row-level `as_of` read, unless it is a derived
  table with no row-level `as_of` and a declared reproducibility horizon; an append-only zipper
  that appends a closing version stays valid.
- Add the `research-lake` spec delta: the run manifest, the pin registry and shared lock, the
  keep-set, fail-closed pinned reads, and the row-level `as_of` precondition.
- Record the T3 snapshot-scale baseline and the pool of snapshots a 200-datasets-per-minute lake
  produces, and add the guide `docs/guides/data-platform/lake-pins-and-expiry.md` with its index
  row.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `research-lake`: adds the run manifest, pin registry and shared lock, keep-set expiry, fail-closed
  pinned reads and the row-level `as_of` precondition.

## Impact

- `packages/di-effect-data/src/di_effect_data/io/storage/lakehouse/` (new `run_manifest.py`,
  `pins.py`, `keep_set.py`) and `contract/dataset.py` (row-level `as_of` check).
- `docs/guides/data-platform/lake-pins-and-expiry.md` and the guide index.
- Out of scope: a real Postgres deployment of the registry, a Kubernetes job for the keep-set,
  the orchestrator adapters' cut records and the second catalog split.
