# Design: Lake Tables for Exported History, Raw ODS and Research-Derived Data, and Freeze the Archive Lake

## Context

- DR-0059, kept by DR-0060: the lake holds a facts zone with raw ODS and exported curated history
  and a research-derived zone. Namespaces are not authorization or retention boundaries; the
  catalog is. The archive lake is frozen read-only, accepts no new export, stays under
  classification, licence and read-only authorization, and is not registered in the lake catalog,
  because registration transfers its files to compaction and expiry. It retires when its last
  dataset is migrated and reconciled. Raw immutable objects are the content authority, the catalog
  commit history and claims tables are the publication authority, and a run manifest records the
  cut each run read.
- DR-0060 section 3: each table has one writer; revisions append new rows; expiry is set long and
  global; inlining is off on exported tables; the facts are few wide tables partitioned by trading
  day; snapshot ids are the cursors and the backtrace pins.
- Current state: the archive package exports Parquet partitions from DolphinDB into a directory
  tree with a JSON manifest, holds a writer lock, stages and quarantines; reconciliation rewrites
  the manifest and moves disagreeing partitions. The lakehouse exporter writes
  `{alias}.{dataset}` in the catalog's main schema, appends manifest rows to
  `{alias}.lake_export_manifest` and sets the catalog's write discipline. The research factors job
  reads the archive's Parquet files through `read_parquet` and writes `lake.bar_factors_daily`.
  No raw ODS landing and no research-derived writer exist.
- Measured in this Change's lane with the workspace DuckDB and DuckLake 1.1 attached to a SQLite
  catalog: `CREATE SCHEMA IF NOT EXISTS lake.curated`, `CREATE TABLE lake.curated.bars`,
  `ALTER TABLE lake.curated.bars SET PARTITIONED BY (dt)` and `duckdb_tables()` reporting
  `schema_name = 'curated'` all work; an attached in-memory catalog accepts the same schema
  statements.

## Goals / Non-Goals

**Goals:** freeze the archive package and example; declare lake namespaces as a closed set with one
writer per namespace; add raw ODS landing; derive research factors from the curated lake with
manifest verification; add the daily lake export example; update tests, specs and guides.

**Non-Goals:** the catalog authorization boundary and grants; the Duckle landing automation; the
migration of a production archive dataset to the lake; migrating existing `main`-schema lake
tables; Iceberg fallback; warm-back policy changes beyond qualified table names.

## Decisions

### 1. The namespace is a closed-set field of the lake table declaration

`LakeDataset` carries `namespace` and accepts only `raw`, `curated` and `research`
(`LAKE_NAMESPACES`). Its `qualified` name is `{namespace}.{name}`. The export manifest's `dataset`
column and the raw manifest's `dataset` column record the qualified name, so one name identifies
one table. Both manifest tables stay in the catalog's `main` schema: they are catalog metadata,
not zone tables. Rationale: the zone a table belongs to becomes part of its identity and its
writer is derived from it. Namespaces do not bound authorization or retention; expiry stays a
single catalog-wide option because DuckLake 1.1 has no per-table expiry.

### 2. Each namespace has one writer, enforced at the lake-facing writer

`export_lake` requires a `curated` declaration, `land_raw_ods` requires `raw`, and
`replace_research_partitions` requires `research`; each refuses any other declaration before it
reads or writes the catalog. The DuckLake adapter (`ducklake.py`) accepts a qualified
`namespace.table` of two plain identifiers and stays policy-free, creating the namespace schema
when it creates a table. The lakehouse modules own the namespace policy; the adapter owns SQL and
transactions. Alternative rejected: a convention with no refusal, which would let the research
job append into the exported table.

### 3. Raw ODS landing replaces the day's partition and appends a manifest revision

`land_raw_ods(connection, dataset, data, *, day, fingerprint, alias="lake", expiry=DEFAULT_EXPIRY)`
returns `RawLanding(written, revision, rows)`. In one `run_ducklake_transaction` it creates
`{alias}.lake_raw_manifest` and the raw table in its namespace when absent, registers the rows
converted to lake types, refuses rows outside `day` and an empty day, reads the latest manifest
revision of the day and returns `RawLanding(False, latest.revision, 0)` without writing when its
fingerprint equals the landing's. Otherwise it applies the write discipline (inlining off, long
expiry) inside the same transaction, deletes the day's rows, inserts the new rows, verifies that
the day's lake stamp equals the source rows' stamp, and appends the next manifest revision
carrying the row count and the fingerprint. Two concurrent landings of one new
fingerprint conflict at commit (partition replacement conflicts in DuckLake), the retry reads the
other landing's manifest row and skips, so the day holds the object once. Alternative rejected:
appending each revision's rows to the raw table, because DuckLake lets two concurrent appends both
commit and would duplicate the object; the earlier cuts stay reachable through the catalog's
snapshots and the source object store.

### 4. Factors read `curated.bars` and verify against the export manifest

`derive_bar_factors(connection, *, dataset=FACTORS_DATASET, version=FACTOR_VERSION)` runs in the
caller's transaction. It refuses a catalog without `lake_export_manifest`; reads the latest
revision per day for `curated.bars`; reads the factor dataset's recorded
`(dt, source_revision, source_fingerprint, factor_version)` sets; chooses each manifest day whose
recorded set differs from `{(revision, fingerprint, version)}`. For every chosen day it computes
the lake partition stamp with `duckdb_stamp` and compares it with the manifest revision's stamp
(rows, high-water mark, fingerprint); a mismatch fails the run naming the day before anything is
written. It derives the factors from `curated.bars` itself (no `read_parquet`), then replaces the
chosen days through `replace_research_partitions` into the `research` table, which applies the
write discipline and creates the table when absent, once the rows are accepted. Each row records
`source_revision`, `source_fingerprint` and `factor_version`.
Alternatives rejected: reading the lake's Parquet files directly (loses the manifest check and
cannot be pinned to the manifest's cut); keeping the manifest checksum column (the export
manifest records revision and fingerprint).

### 5. The archive package and example are frozen read-only

The archive export module, the DolphinDB archive source, the writer lock, staging, quarantine and
`write_manifest` are deleted; tests of the archive package assert the public surface holds no
writer. `reconcile_archive` reads the manifest, checks it and reports each partition's finding; it
writes no file, creates no directory and takes no lock, so a read-only root reconciles. An
archive root left with `_writer.lock` or `_quarantine` entries from earlier exports is read as it
is; reconciliation ignores them and the owner may delete them. The archive example builds only
`archive_bars_reconcile` and reads only the archive root from the environment. Reconciliation
stays the read-only evidence that a dataset agrees with its manifest; the lake export replaces the
archive export job.

### 6. A lakehouse example exports the curated bars

`examples/data_platform/lakehouse/pipeline.py` declares `BARS_LAKE` in `curated` with the same
columns as the archive's bars dataset plus the `dt` date partition column; reads the DuckLake
catalog, data path, timezone and DolphinDB connection settings from the environment when a step
runs; runs `DolphinDbLakeSource` through `export_lake` up to the last closed day in one
`connect_ducklake` connection; and builds the daily `lake_bars_export` pipeline. Its Dagster
bundle joins the archive and research bundles in the repository.

## Alternatives Rejected

- **Keep the archive export behind a flag.** The archive receives no new export; a reachable
  writer contradicts the freeze and keeps the lock and quarantine the freeze removes.
- **Register the archive in the lake catalog.** Registration hands its files to compaction and
  expiry, which the archive's read-only licence and classification policy forbids.
- **Qualify tables in SQL strings only.** The writer check and the closed namespace set need the
  declaration to carry the namespace.

## Risks / Trade-offs

- Schema creation inside the landing and export transactions commits with the transaction; the
  SQLite-catalog and DuckLake integration suites prove it in this Change. A catalog user without
  schema-creation grants would fail at the first export to a new namespace; grants are outside
  this Change.
- Existing `main`-schema tables from earlier lakehouse runs are not migrated; the examples and
  tests use fresh catalogs, and a caller migrating one starts a `curated` table.
- The factors dataset changes columns and namespace; the earlier `main` factor table is derived
  data that the new job never reads.
- A read-only reconciliation test depends on the test user having write permission outside the
  read-only root; on a read-only filesystem it would pass trivially, and the test still asserts
  the report.

## Migration Plan

- Delete the archive export code and tests; rewrite the archive reconcile tests and example tests.
- Give every lake declaration a namespace: tests use `curated` for exported bars; the factors
  example declares its output in `research`; SQL and manifest expectations move to
  `{alias}.{namespace}.{name}` and qualified manifest dataset names.
- The research example stops reading `DI_EFFECT_ARCHIVE_ROOT`; the archive example keeps it for
  reconciliation.
- No production data migration is part of this repository's Change; the examples use ephemeral
  catalogs.
