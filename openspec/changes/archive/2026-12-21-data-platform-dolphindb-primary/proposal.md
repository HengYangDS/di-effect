# Proposal: Declare DolphinDB Primary, CDC Ingest and the Lakehouse Export in data-platform

## Why

DR-0060 (2026-12-19) reversed the target: DolphinDB is the primary warehouse and compute hub for
the service window, DuckLake is the open lakehouse for exported older history and low-frequency
data, and CDC and stream tables are the ingest mechanism. The `data-platform` specification and the
target contract in `di_effect_data.platform.target_architecture` still name SeaTunnel as the primary
ingest plane with Zeta, Flink and Debezium engine profiles, and the DolphinDB requirement still
leaves object and file storage as archive, replay or interchange surfaces only. DR-0060's
Consequences say those claims change with the Change that builds them. The exporter, the warm-back
and the DolphinDB and ClickHouse connectors landed in `lake-export-warmback` with `skip_specs: true`;
its proposal left their requirements to the delta Changes that follow in DR-0060's Change sequence.

## What Changes

- **Requirement removed.** `SeaTunnel Primary Ingest Plane` is removed from `data-platform`.
  SeaTunnel is no longer a selected target plane and the repository holds no SeaTunnel code.
- **Two authorities by interval.** `DolphinDB Primary System Of Record` is restated: DolphinDB is
  the primary warehouse, system of record and compute hub for the service window, including the
  first landing of minute-frequency and higher-frequency data; DuckLake is the open lakehouse for
  exported older history, raw ODS landing, cross-source comparison and revision, and
  research-derived data. One authority per interval; data flows one way from DolphinDB to the lake;
  warm-back is an on-demand load and never a dual write; the hot-path fallback reads the lake
  directly when DolphinDB does not qualify. The requirement declares DolphinDB's engine roles
  (TSDB, PKEY, IOT, OLAP, optional IMOLTP, VectorDB, TextDB) and tiered storage.
- **Requirement added: CDC And Stream Tables Ingest.** High-frequency data enters through HA stream
  tables and is processed by Orca stream graphs; Orca's exactly-once holds only when every public
  stream table other than the source is keyed; HA stream table writes are not transactional and rely
  on key-column deduplication. Upstream changes enter by source: MySQL through `subscribeBinlog`
  into PKEY and a separate append-only change table, PostgreSQL and Oracle through Debezium and
  Kafka into PKEY, lake tables through `table_changes` with persistent cursors, and files, object
  storage and APIs through Duckle at-least-once.
- **Requirement added: Lakehouse Export Of Closed Trading Days.** A lake-side exporter pulls each
  closed trading-day partition by Arrow through the DolphinDB Python API, converts it with the lake
  encoding (naive exchange-local timestamps become timezone-aware instants and decimals are cast to
  the declared lake scale; warm-back reverses both and carries DECIMAL128 as strings cast with
  `decimal128(s, scale)`), and commits the data rows and the manifest row in one DuckLake transaction under the recorded
  write discipline, leaving a high-water mark and a fingerprint. A repeat export of an unchanged day
  writes nothing; new rows append a revision; changed or removed exported rows and invalid days are
  refused with nothing written.
- **Requirement added: Warm Back From The Lake.** A day is warmed back only when its high-water mark
  or fingerprint differs from the target's mark, from a pinned snapshot, and is recorded only after
  the read-back stamps as the manifest says; warm-back writes nothing to the lake. A holder without
  a multi-table transaction keeps its own mark ledger and loads Arrow through its bridge.
- **Target contract.** `target_architecture` (schema `v2`) drops `primary_ingest`,
  `ingest_engine_policy` and the SeaTunnel role membrane. It declares the open lakehouse and its
  fallback, the warehouse engine roles, the tiered-storage options, the stream ingress, the CDC
  ingress by source and the one-way lake exchange; the role membranes are Orca, DolphinDB, DuckLake,
  OpenMetadata and Polars. Validation reports each changed declaration.
- **Documentation.** The quant-platform blueprint and the DolphinDB evaluation note state the target
  DR-0060 records instead of the SeaTunnel ingest target and the lakehouse-first exclusion.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `data-platform`: removes `SeaTunnel Primary Ingest Plane`; modifies `DolphinDB Primary System Of
Record` and `Support Claims State Current Or Target Status`; adds `CDC And Stream Tables Ingest`,
  `Lakehouse Export Of Closed Trading Days` and `Warm Back From The Lake`.

## Impact

- `packages/di-effect-data/src/di_effect_data/platform/target_architecture.py`.
- `tests/unit/di_effect_data/platform/test_target_architecture.py`,
  `tests/unit/di_effect_data/platform/test_target_topology_boundary.py` and
  `tests/unit/repository/test_data_platform_claims.py`.
- `docs/guides/data-platform/quant-platform-blueprint.md` and `docs/research/dolphindb-evaluation.md`.
- No runtime, connector or data-path behaviour changes: the exporter, the warm-back, the DolphinDB
  lakehouse connectors and the ClickHouse warm-back target already exist and keep their tests.
