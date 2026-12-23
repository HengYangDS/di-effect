# Proposal: Retire Exported Warehouse Partitions Only After Reconciliation

## Why

DR-0060 (kept from DR-0059) says the lake becomes the authority for history older than the
service window only after export and checksum reconciliation, and a DolphinDB partition past the
window is deleted only after its export to the lake and that reconciliation. The kit exports
closed days to the lake and records each day's stamp in the export manifest, but it has no step
that says which warehouse partitions may be dropped: nothing compares a warehouse partition's
stamp with the manifest or re-checks the lake rows before a delete.

## What Changes

- **A retirement decision.** `retirable_partitions` in
  `di_effect_data.io.storage.lakehouse.retirement` takes the warehouse partitions still held,
  each with its current stamp, and the last day past the service window, and returns the days
  that may be deleted and the days that must be held, each with its reason.
- **Four reasons to hold a partition.** It is inside the service window, the export manifest
  holds no revision for its day, the warehouse partition's stamp differs from the latest
  revision's stamp, or the lake rows no longer stamp as that revision.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `data-platform`: adds the requirement that an exported warehouse partition retires only after
  reconciliation, with its scenarios.

## Impact

- `packages/di-effect-data/src/di_effect_data/io/storage/lakehouse/retirement.py`
- `tests/unit/di_effect_data/io/storage/lakehouse/test_retirement.py`
- `docs/guides/data-platform/ducklake-research-zone.md`

Out of scope: issuing the delete in DolphinDB, DolphinDB's own cold-volume tiering, expiry and
the warm back.
