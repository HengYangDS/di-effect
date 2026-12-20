# Proposal: Export Closed DolphinDB Partitions into DuckLake and Warm-Back to the OLAP Holder

## Why

DR-0060 made DolphinDB the primary warehouse for the service window and DuckLake the open
lakehouse for exported history. It fixed the export path as a lake-side Arrow pull of each closed
trading-day partition, with the data and its manifest rows in one DuckLake transaction, a
high-water mark and a fingerprint, under the DuckLake write discipline; it also fixed warm-back as
a one-way loaded copy from the lake to an OLAP holder, never a dual write. DR-0061 assessed
ClickHouse for the OLAP layer, named two candidate bridges from DuckLake to ClickHouse (Parquet files
through the `s3` table function, or Arrow through DuckDB uploaded to ClickHouse) and required
warm-back to ClickHouse to be idempotent by the high-water mark; DR-0064 records the owner's
correction that ClickHouse is the primary warehouse candidate when DolphinDB is not used, within
the complete replacement stack. DR-0062 measured both
bridge paths on loopback, left the choice to this Change and kept the `s3` cross-host path
unmeasured. Today the repository holds the DuckLake storage helpers and the frozen archive lake's
exporter, but no lake-side exporter, no manifest of exported history, no warm-back and no
ClickHouse connector.

## What Changes

- Add `docs/decisions/dr-0063-ducklake-bridge-arrow-through-duckdb.md` naming the bridge: a DuckDB
  session reads the lake at a pinned snapshot as Arrow and the warm-back uploads the Arrow IPC
  stream to ClickHouse over HTTP. Update DR-0061 and DR-0062 in part with their relations and
  marks, and record DR-0063 in the decision index.
- Add `docs/decisions/dr-0064-clickhouse-primary-warehouse-candidate.md` recording the owner's
  correction that the ClickHouse question is the complete replacement stack when DolphinDB is not
  used; mark the replaced scope sentences of DR-0061 and record DR-0064 in the decision index.
- Add the `di_effect_data.io.storage.lakehouse` package: the declaration of an exported lake table
  and its partition stamp (rows, high-water mark, fingerprint); the canonical lake encoding and
  its DuckDB rendering; the lake-side exporter that pulls closed partitions from a source, converts
  them into lake types, verifies the written partition and appends the manifest row in one
  DuckLake transaction under the write discipline; and warm-back from a pinned snapshot to a holder
  target, idempotent by the recorded high-water mark and fingerprint and verified by a round-trip
  fingerprint.
- Add `DolphinDbLakeSource` and `DolphinDbWarmBackTarget` in the DolphinDB connector: pull a
  closed partition through the Python API as Arrow-compatible rows; warm back with the pandas
  carrier, exchange-local naive timestamps and DECIMAL128 cast from strings with
  `decimal128(s, scale)`.
- Add the ClickHouse warm-back target that uses the chosen bridge: Arrow IPC stream over HTTP,
  partition replacement by day, a ledger of high-water marks and fingerprints, and stamp recording
  after verification.
- Add unit tests in the default environment, an integration test in the `ducklake` session against
  a real DuckLake catalog (added to `DUCKLAKE_TESTS`), and a heavy service test against the stack's
  DolphinDB that exports closed partitions, revises and warms back.

## Capabilities

### New Capabilities

None. The requirements of the lakehouse export and warm-back enter `data-platform` and the lake
specifications with the delta Changes that DR-0060's Change sequence lists after this one.

### Modified Capabilities

None. This Change sets `skip_specs: true`; its tests prove the exporter and warm-back behaviour
before the delta Changes declare it.

## Impact

- New package `packages/di-effect-data/src/di_effect_data/io/storage/lakehouse/`.
- New connector modules under `packages/di-effect-data/src/di_effect_data/io/connectors/database/dolphindb/lakehouse.py`
  and `packages/di-effect-data/src/di_effect_data/io/connectors/database/clickhouse/`.
- New tests under `tests/unit/di_effect_data/io/storage/lakehouse/`,
  `tests/unit/di_effect_data/io/connectors/database/`, `tests/integration/di_effect_data/` and
  `tests/services/heavy/`; `noxfile.py` gains the new integration test module in `DUCKLAKE_TESTS`.
- `docs/decisions/dr-0063-ducklake-bridge-arrow-through-duckdb.md`,
  `docs/decisions/dr-0064-clickhouse-primary-warehouse-candidate.md`,
  `docs/decisions/dr-0061-clickhouse-olap-fallback.md`,
  `docs/decisions/dr-0062-clickhouse-gate-measurement.md`, `docs/decisions/README.md`.
- No optional-dependency group changes: the exporter uses DuckDB, which the default test
  environment carries; the DolphinDB and ClickHouse holders need pandas and pyarrow, which the
  `ducklake` and `services` groups carry.
