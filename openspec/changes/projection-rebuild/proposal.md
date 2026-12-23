# Proposal: Rebuild a Warehouse Projection From the Lake by a Full Scan

## Why

DR-0060 makes DolphinDB a projection rebuilt from the lake row by row by a full scan. The kit
has the warm-back of exported days up to a `through` day, with the mark ledger and the read-back
verification, but no step that rebuilds a projection from every day the lake manifest lists: a
caller must know the latest day and pass it as the boundary, and a forgotten day is silently
left out.

## What Changes

- **A full rebuild step.** `rebuild_projection` in `di_effect_data.io.storage.lakehouse.warmback`
  warms back every day the lake export manifest lists for the table, up to the manifest's latest
  day, at the current state or a pinned snapshot, with the same verification and mark ledger as
  `warm_back`.
- **Nothing when there is nothing to rebuild.** A catalog without the manifest, or without a
  manifest row for the table, rebuilds nothing.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `data-platform`: adds the requirement that a warehouse projection is rebuilt by a full scan
  of the lake, with its scenarios.

## Impact

- `packages/di-effect-data/src/di_effect_data/io/storage/lakehouse/warmback.py`
- `tests/unit/di_effect_data/io/storage/lakehouse/test_projection_rebuild.py`

Out of scope: a DolphinDB client and its load statements, the rebuild duration measurement, and
the stream runtime.
