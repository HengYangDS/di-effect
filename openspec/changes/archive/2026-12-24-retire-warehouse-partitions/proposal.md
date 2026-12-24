# Proposal: Retire Exported Warehouse Partitions In The Warehouse

## Why

DR-0060 makes the lake the authority for history older than the service window only after its
export and checksum reconciliation, and deletes the DolphinDB partitions past the window then.
`retire-exported-partitions` gives the decision (`retirable_partitions`), and the DolphinDB source
connector lists and fetches a table's days, but nothing deletes a retirable day in the warehouse
or stamps a warehouse day for the decision. The caller has to do both by hand while the decision
leaves them out of scope.

## What Changes

- **A warehouse day is stamped as the lake encodes it.** `source_day_stamp` in
  `di_effect_data.io.storage.lakehouse.export` registers one warehouse day's rows through the
  export's own conversion and returns its `PartitionStamp`.
- **The warehouse drop.** `DolphinDbLakeSource.drop_day` deletes one day's rows from the table and
  reads the table back; a day that still holds rows fails the drop.
- **The apply step.** `retire_exported_partitions` in
  `di_effect_data.io.storage.lakehouse.retirement` lists the days the warehouse holds, stamps
  them, takes the retirement decision, and drops the deletable days. A day whose warehouse rows
  changed between the decision and its drop is held as `source_changed` and kept.

Out of scope: DolphinDB's cold-volume tiering (`hoursToColdVolume`, `retentionHours`), a schedule
or pipeline step, and expiry of lake snapshots.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `data-platform`: adds the requirement that retirable warehouse partitions are dropped in the
  warehouse only after reconciliation, and that a changed day is kept.

## Impact

- `packages/di-effect-data/src/di_effect_data/io/storage/lakehouse/export.py`
- `packages/di-effect-data/src/di_effect_data/io/storage/lakehouse/retirement.py`
- `packages/di-effect-data/src/di_effect_data/io/connectors/database/dolphindb/lakehouse.py`
- `tests/unit/di_effect_data/io/storage/lakehouse/test_retirement.py`
- `tests/unit/di_effect_data/io/connectors/database/test_dolphindb_lakehouse.py`
- `docs/guides/data-platform/ducklake-research-zone.md`
