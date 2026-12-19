# Design: DolphinDB as the Primary Warehouse and Compute Hub, With DuckLake as the Open Lakehouse

## Context

The owner reversed the direction of DR-0059 on 2026-12-19: DolphinDB 3.x is the primary warehouse
and compute hub, DuckLake is the open lakehouse, and CDC is used throughout. `proposal.md` states
why the record changes; `DR-0060` records the accepted rulings and marks the parts of `DR-0059`
that it replaces. This design carries the architecture of the fusion, the diff against DR-0059,
the gates with their measured results, the risks and the Change sequence that lands the
specification deltas. The affected capabilities are `data-platform`, `archive-lake`,
`research-lake` and `research-factors`; `catalog-lineage` and `telemetry` are unaffected. DR-0035,
DR-0050, DR-0051 and DR-0053 still bound the repository design.

## Goals / Non-Goals

**Goals.**

- Serve every frequency from one design: intraday and high-frequency data lands in DolphinDB,
  long history and low-frequency data live in DuckLake, and each interval of history has one
  authority.
- Use CDC throughout: upstream database changes into PKEY, stream tables as the change log inside
  DolphinDB, `table_changes` inside the lake, and at-least-once delivery for files and APIs.
- Export from DolphinDB to the lake one way, per closed trading-day partition, by Arrow through the
  Python API, with a high-water mark, a fingerprint and one manifest transaction.
- Keep the semantics of DR-0059 that do not depend on where history is authoritative: the time
  contract, claims and verdicts, quality gates, identity and governance, orchestration and
  resource boundary.
- Record every gate and its measured result in one place so the next Change knows what is proved
  and what is not.

**Non-Goals.** Building the exporter, the feasibility changes or the specification deltas; this
Change records the decision and the design. Answering the open owner questions; their list is in
DR-0060.

## Architecture

### 1. One semantic owner per behaviour

| Behaviour                                                  | Semantic owner                                                                                   |
| ---------------------------------------------------------- | ------------------------------------------------------------------------------------------------ |
| Intraday and high-frequency facts in the service window    | DolphinDB: HA stream tables, Orca, TSDB / IOT / PKEY / OLAP                                      |
| Export cut, high-water mark and fingerprint                | Lake-side exporter, one DuckLake transaction per closed partition                                |
| Exported and older history, raw ODS, research-derived data | DuckLake: Parquet files and the PostgreSQL catalog                                               |
| Upstream database change capture                           | MySQL binlog into PKEY; Debezium and Kafka into PKEY; append-only change tables                  |
| Change inside DolphinDB                                    | Stream tables; Orca and streaming SQL consume by offset                                          |
| Change inside the lake                                     | `table_changes` with persistent cursors; DuckWake, ducklake-cdc-extension and OpenIVM candidates |
| Change of files, object storage and APIs                   | Duckle at-least-once with a conservative fingerprint (ETag, Last-Modified, size)                 |
| Tiered storage in the service window                       | DolphinDB `hoursToColdVolume` and `retentionHours`, cold volume read-only                        |
| Time contract, claims, verdicts, gates                     | Kept from DR-0059; carrier follows the data's authority                                          |
| Access, audit, orchestration, resources                    | Kept from DR-0059 unchanged                                                                      |

### 2. Flow

- **Intraday path.** Market gateways write HA stream tables; Orca stream graphs run cleaning, bar
  building, order-book reconstruction and factors; results land in TSDB, IOT and the risk and
  strategy side; replay sends history through the same stream graphs so backtest and production
  share one code path.
- **Export path.** When a trading-day partition closes, the lake-side exporter pulls it by Arrow,
  converts timezone-aware timestamps to exchange-local naive timestamps and DECIMAL128 to strings,
  and writes the data and the manifest rows in one DuckLake transaction with a high-water mark
  and a fingerprint. The DolphinDB Parquet plugin is not used.
- **Warm-back path.** When a need arises, the exporter reads Arrow from the lake and uploads to
  DolphinDB: DECIMAL128 arrives as strings and is cast with `decimal128(s, scale)`; timezone-aware
  timestamps are converted to exchange-local naive timestamps before upload; a pyarrow table is
  not accepted by the server, so pandas is the carrier. This path is not a dual write.
- **Low-frequency path.** Daily and lower-frequency files and API data land in the lake raw zone,
  are processed incrementally by snapshot change in the lake, and are loaded into DolphinDB OLAP
  or TSDB for serving; text and vectors also index into TextDB and VectorDB.
- **Upstream reference data.** MySQL changes enter PKEY through `subscribeBinlog` with
  `checkpointTable`; the current state is deduplicated by primary key in PKEY; a second
  subscription writes an append-only change table whose history is exported to the lake.

### 3. Lake layout and write discipline

The lake keeps the two policy zones of DR-0059: a facts zone with raw ODS and exported curated
history, and a research-derived zone. Each table has one writer; revisions append new rows;
expiry is set long and is global; inlining is off on exported tables; the facts are few wide
tables partitioned by trading day. Snapshot ids are the cursors and the backtrace pins. The frozen
archive lake keeps its DR-0059 policy and receives no new export.

## Decisions

### 1. Diff against DR-0059

| Topic                     | DR-0059 as accepted                                    | This design                                                                                         |
| ------------------------- | ------------------------------------------------------ | --------------------------------------------------------------------------------------------------- |
| Historical authority      | The lake is the one historical authority               | DolphinDB owns the service window, the lake owns exported older history; one authority per interval |
| DolphinDB role            | Rebuildable read-only projection from a full lake scan | Primary warehouse, first landing point for minute frequency and higher, compute hub                 |
| Stream runtime            | Candidate in phase 2                                   | Orca as the intraday stream-graph runtime, pending its gates                                        |
| CDC                       | Micro-batch in phase 0, streaming later                | Binlog into PKEY, stream tables as change log, `table_changes` in the lake, Duckle at-least-once    |
| Cold and hot tiers        | Open                                                   | DolphinDB tiered storage for the service window; the lake for older history                         |
| Hot-path fallback         | Read lake Parquet directly when DolphinDB fails a gate | Kept as fallback                                                                                    |
| Revision and traceability | Lake correction views and revision tables              | Semantics kept; carrier is split by authority; revision in the lake is append-only                  |
| Export method             | Open                                                   | Lake-side exporter pulls Arrow by the Python API                                                    |
| Lake format               | DuckLake, Candidate                                    | DuckLake with the write discipline; Iceberg v2 with Lakekeeper as fallback                          |

### 2. Decisions carried from DR-0059

Kept as DR-0059 states them: the three-layer time contract, finality, read modes, immutable
claims and the as-of-k derived view; retention and consistency with one controlled writer, a guard
row, the pin registry and expiry off until the pin registry and keep-set exist; the nine domain
objects, four fact shapes, corrections, verdicts and versioned arbitration rules; three-state
quality gates, bounded replacement and waivers; one OIDC identity, four principal kinds, policy
compiled to native grants, classification lattice, licence rules and the independent audit; one
lead orchestrator, the kit's IR as the only source, the lake and registry in an independent
Postgres schema, repair as re-materialization, resource declarations reaching the Pod and every
declared policy key having a reader.

### 3. Gates and measured results

Environment: loopback MinIO and PostgreSQL 17.12 on one host; DuckDB 2.0.1 limited to two threads
(extension items one thread); DolphinDB 3.00.6 in a container; Lakekeeper 0.15.3 and PyIceberg
0.12.0 for the Iceberg fallback. These figures show mechanism and order of magnitude, not
cross-host latency.

| Gate                                                  | Measured                                                                                                                                                                                                                                                                  | Status                                  |
| ----------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------- |
| Partition read and write                              | 5 million rows, 8 columns: write 0.66 s, read 0.035 s; DolphinDB 1 million rows pulled by Arrow in 0.11 s, peak 319.5 MB                                                                                                                                                  | passed                                  |
| Commit time against table count                       | median 3.9, 3.6 and 5.1 ms at 10, 100 and 1000 tables; 3.2 ms median at 5000 tables; #1847 not reproduced                                                                                                                                                                 | passed                                  |
| Cleanup safety on MinIO                               | 9 live files kept, 0 orphans, data identical after expiry and cleanup                                                                                                                                                                                                     | passed                                  |
| Revision against export concurrency                   | DELETE and INSERT both directions conflict; INSERT and INSERT succeed (#1895 reproduced)                                                                                                                                                                                  | passed by the write discipline          |
| Snapshot scale                                        | 3650 snapshots: commit median 13 ms, scan 0.89 s; 10000 snapshots: commit median 4.3 ms, scan 0.832 s; #1892 not reproduced                                                                                                                                               | passed                                  |
| Type fidelity                                         | DECIMAL(18,4), DECIMAL(38,10) and timestamptz round-trip exactly in DuckLake                                                                                                                                                                                              | passed                                  |
| Concurrent appends                                    | two processes, 40 appends to one table, all succeeded, no orphan                                                                                                                                                                                                          | passed                                  |
| Arrow pull and upload                                 | pull: pandas table, DECIMAL32/64/128 exact, naive TIMESTAMP; upload: pyarrow refused, pandas stops at DECIMAL64 and refuses timezone-aware; string cast and exchange-local naive conversions pass, PKEY dedup and update pass, stream append of 100000 rows in about 1 ms | passed, warm-back needs the conversions |
| Known issues                                          | #1894 out-of-order files, #1996 inline delete residue, #2031 filter estimation reproduced and avoided by discipline; #1105 not reproduced                                                                                                                                 | recorded                                |
| Iceberg fallback                                      | PyIceberg wrote 3000 rows through Lakekeeper, DuckDB `iceberg_scan` read them back; `iceberg_to_ducklake` rejected Iceberg 1.1; DuckDB REST read failed with 403 and no credentials                                                                                       | write and read pass; migration fails    |
| Orca throughput and checkpoint recovery               | not measured                                                                                                                                                                                                                                                              | open                                    |
| Exactly-once conditions                               | documented: all public non-source stream tables must be keyed; not measured                                                                                                                                                                                               | open                                    |
| DolphinDB licence billing, OIDC, HA stream write rate | not measured; OAuth is documented, OIDC is not                                                                                                                                                                                                                            | open                                    |
| Cross-host object-storage latency                     | not measured; all figures are loopback                                                                                                                                                                                                                                    | open                                    |
| Scale beyond 5000 tables and 10000 snapshots          | not measured                                                                                                                                                                                                                                                              | open                                    |

## Risks / Trade-offs

- **One-way export is not real time.** The lake lags the warehouse by one closed trading day.
  Research that needs the current day reads DolphinDB; this is the accepted cost of the bounded
  manifest and checksum.
- **Write discipline relies on the exporter.** If the exporter violates one writer, appended
  revisions or long expiry, #1895 and the reproduced issues return. The discipline is part of the
  exporter's contract and its tests.
- **Warm-back carries conversions that can fail silently.** DECIMAL128 must travel as strings and
  be cast at the target; a naive `to_pandas` upload loses DECIMAL128 precision. Round-trip
  checksums are a gate of the warm-back Change.
- **Orca and the DolphinDB gates are unmeasured.** If Orca, checkpoint recovery, exactly-once,
  the licence or OIDC fails, the stream runtime or the authentication route is reconsidered; the
  hot-path fallback of reading the lake directly stays available.
- **DR-0059 remains partly in force.** A reader must read the marks in DR-0059 together with
  DR-0060; the four marked sentences and list items are the whole of what changes.

## Change sequence

| Step | Change                                                                   | Lands                                                                                                                                                   |
| ---- | ------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1    | `dolphindb-lake-fusion-revision` (this Change)                           | DR-0060 and the marks on DR-0059                                                                                                                        |
| 2    | The exporter Change                                                      | Lake-side Arrow pull, closed-partition export, manifest transaction, high-water mark and fingerprint; its tests cover the write discipline              |
| 3    | The DolphinDB-side gate Change                                           | Orca throughput, checkpoint recovery, exactly-once conditions, licence billing, OIDC and HA stream write rate; records the results in a decision record |
| 4    | The `data-platform` delta Change                                         | DolphinDB primary with CDC and stream tables, Orca, tiered storage and the lakehouse export as declared requirements and tests                          |
| 5    | The `research-lake`, `research-factors` and `archive-lake` delta Changes | Lake tables for exported history, raw ODS and research-derived data; the frozen archive policy unchanged                                                |

## Verification

- This Change sets `skip_specs: true` in `.openspec.yaml` because it records a decision and
  changes no requirement; `openspec validate --all --strict --json` passes with no delta spec.
- The record form is checked by the repository's documentation checks: the decision record carries
  the five sections in order, the required front matter keys in order, `updated_by` on DR-0059 and
  `updates` on DR-0060, one mark per replaced sentence or list item with its link, and the index
  rows in `docs/decisions/README.md`.
- The Change cites `DR-0059` and `DR-0060` in its artifacts; the record's identifier
  `dolphindb-lake-fusion-revision` resolves the binding.
- `ethos lane format --check` passes on the changed Markdown files.
