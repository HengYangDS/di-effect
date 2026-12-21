# Proposal: Share the DolphinDB Table Scaffolding and the Lakehouse Test Helpers

## Why

The independent review of `lake-export-warmback` named two cleanups and left them out of that
Change. `DolphinDbLakeSource` and `DolphinDbWarmBackTarget` repeat the table binding, script
constants, version description, day listing and column-type lookup that `DolphinDbArchiveSource`
already holds, so a change to how a DolphinDB table is bound or read would have to be made in two
places. In the tests, `test_export.py` and `test_warmback.py` each define the same day constants
and the same `MemorySource`, so a change to the in-memory source reaches one test file and misses
the other.

## What Changes

- A new module `packages/di-effect-data/src/di_effect_data/io/connectors/database/dolphindb/table.py`
  holds the scaffolding the two DolphinDB sources share: the inline client protocol, the table-load
  and day script constants, the table binding (location params, one script run, the server version
  and the days the table holds up to a boundary), the server column-type lookup, the once-per-
  declaration check, and the select-one-day script. `DolphinDbArchiveSource`, `DolphinDbLakeSource`
  and `DolphinDbWarmBackTarget` build on it; each source keeps its own declaration's type rules and
  its own error type.
- `tests/_lakehouse.py` gains the day constants `FIRST`, `SECOND`, `TODAY` and `MemorySource`;
  `test_export.py` and `test_warmback.py` import them instead of defining their own.
- No behaviour changes: the scripts sent to DolphinDB, the params, the error types and messages,
  the public classes and their constructor arguments stay the same. The inline client protocol
  moves from both connector modules to `table.py`, and the warm-back holder also inherits the
  base's `describe()`.

Out of scope: any change to the lake encoding, the manifest, the warm-back protocol, the ClickHouse
connectors or the heavy service test's own fixtures.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. The export, warm-back and archive behaviour and their requirements are unchanged; the
existing requirements still hold as written.

## Impact

- `packages/di-effect-data/src/di_effect_data/io/connectors/database/dolphindb/`: a new `table.py`
  and the two sources and one holder rebuilt on it.
- `tests/_lakehouse.py`, `tests/unit/di_effect_data/io/storage/lakehouse/test_export.py`,
  `test_warmback.py`, and the archive source's test double signature.
- No dependency, lockfile, manifest or decision record changes.
