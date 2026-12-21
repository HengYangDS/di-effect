# Proposal: Lake Tables for Exported History, Raw ODS and Research-Derived Data, and Freeze the Archive Lake

## Why

DR-0060 (2026-12-19) keeps the lake's two policy zones, with the catalog as the boundary, and the
frozen archive lake with its DR-0059 policy: read-only, no new export, not registered in the lake
catalog, and retired only when its last dataset is migrated and reconciled. Its Change sequence
leaves the `research-lake`, `research-factors` and `archive-lake` deltas to this Change. Today the
archive package still exports, locks, stages and quarantines partitions, and the research factors
job reads its Parquet files directly; the lakehouse exporter writes tables into the catalog's main
schema, no raw ODS landing exists, and no research-derived writer exists.

## What Changes

- **The archive lake is frozen.** The archive export, its DolphinDB source, its writer lock,
  staging and quarantine are removed. Reconciliation becomes read-only: it reports missing,
  unreadable and mismatching partitions without rewriting the manifest, moving files or taking a
  lock, and works on a read-only archive root. The archive example builds only the reconcile
  pipeline and reads only the archive root from the environment.
- **Lake tables live in policy namespaces.** A lake table declaration names its namespace from the
  closed set `raw` (ODS landing) and `curated` (exported history) in the facts zone, and `research`
  (research-derived data). Each namespace has one writer: the exporter writes `curated`, the raw
  landing writes `raw`, and research partition replacement writes `research`; each refuses a
  declaration in another namespace.
- **Raw ODS landing.** `land_raw_ods` lands one closed day's rows with the fingerprint of the
  landed source object, replacing the day's raw partition and appending a manifest revision in one
  DuckLake transaction. A repeated fingerprint writes nothing; a new fingerprint appends the next
  revision; invalid rows are refused.
- **Research factors read the curated lake.** The daily bar factors job reads `curated.bars` and
  `lake_export_manifest`, verifies each chosen day's lake rows against the manifest's latest
  revision stamp, records the source revision and fingerprint with the factor version, and writes
  the `research` dataset `bar_factors_daily`.
- **Lake export example.** A daily `lake_bars_export` pipeline exports the bars table from
  DolphinDB into `curated.bars`, replacing the archive export job; the archive example keeps the
  reconciliation and the research example keeps the factor job.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `archive-lake`: removes the export-era requirements; modifies the digest, encoding,
  reconciliation and partition path requirements; adds the frozen archive, read-only
  reconciliation and root configuration requirements.
- `research-lake`: adds the policy namespaces, one writer per table, raw ODS landing and write
  discipline requirements.
- `research-factors`: replaces the archive-sourced requirements with lake-sourced ones and states
  the recorded source revision and fingerprint.

## Impact

- `packages/di-effect-data/src/di_effect_data/io/storage/archive/` (export removed; layout,
  manifest and reconcile changed) and `io/connectors/database/dolphindb/archive.py` (removed).
- `packages/di-effect-data/src/di_effect_data/io/storage/lakehouse/` (dataset, export, landing,
  derived) and `io/storage/ducklake.py` (qualified names).
- `examples/data_platform/archive/`, `examples/data_platform/research/`,
  `examples/data_platform/lakehouse/` (new), the Dagster repository, `example_catalog.py` and
  `examples/index.md`.
- Unit, integration and service tests of the archive, lakehouse, DuckLake, connectors and examples.
- `docs/guides/data-platform/` pages for the archive lake, the DuckLake research zone and the
  blueprint.
