# Design: ClickHouse as the Same-Gates Fallback for the OLAP Layer

## Context

DR-0060 made DolphinDB the primary warehouse and compute hub and gave its OLAP engine long-period
aggregates and wide daily or financial tables. The same record listed "ClickHouse as the warehouse
instead of DolphinDB" under Alternatives Rejected as not evaluated, and named ClickHouse an
unevaluated serving-layer alternative behind the same gates. On 2026-12-19 the owner asked whether
ClickHouse could be a fallback for DolphinDB and chose the evaluation of ClickHouse as a
same-gates fallback for the OLAP layer. `proposal.md` states why the record changes; `DR-0061`
records the ruling and marks the bullet of `DR-0060` it replaces. This design carries the
comparison, the bridge from DuckLake, the gates and the boundary. The affected capability is
`data-platform`; `archive-lake`, `research-lake`, `research-factors`, `catalog-lineage` and
`telemetry` are unaffected.

## Goals / Non-Goals

**Goals.**

- Decide whether ClickHouse can hold the OLAP layer (long-period aggregates and wide daily or
  financial tables) behind the same gates as DolphinDB when DolphinDB fails a gate that touches
  that layer.
- Separate the roles ClickHouse covers from the roles it does not, so that the fallback is not
  read as a second warehouse.
- Name the bridge from DuckLake and the unmeasured gates.

**Non-Goals.** Building or proving the ClickHouse route; measuring any gate; changing a
requirement or a package; replacing the DR-0059 hot-path fallback of reading the lake directly.

## Architecture: role comparison

The facts below were read on 2026-12-19 from the ClickHouse official documentation, changelogs and
repository listed under Evidence in `DR-0061`.

| Role in DR-0060                                    | ClickHouse capability                                                                                                                                                                                                                                                             | Verdict for the fallback                                        |
| -------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------- |
| OLAP: long-period aggregates, wide daily tables    | MergeTree column store, materialized views, ReplacingMergeTree for eventual deduplication, TTL and partition operations, storage policies moving parts to S3                                                                                                                      | qualifies behind the gates                                      |
| Tiered storage in the service window               | Storage policy with a local hot volume and an S3 cold volume; TTL moves data between volumes                                                                                                                                                                                      | qualifies as a serving tier                                     |
| Service-window authority in warehouse format       | ReplicatedMergeTree with ClickHouse Keeper; Apache 2.0 open-source distribution                                                                                                                                                                                                   | qualifies for the OLAP interval only                            |
| Lake-side export by Arrow                          | Arrow and ArrowStream input and output formats; Python client returns pandas or Polars DataFrames from Arrow (`query_df_arrow`); types without an Arrow mapping use `output_format_arrow_unsupported_types`                                                                       | gate: speed, DECIMAL128 and timezone-naive timestamp fidelity   |
| Lake read and warm-back                            | `s3` table function reads Parquet; `iceberg`, `deltaLake`, `hudi` and `paimon` table functions; DataLakeCatalog for Iceberg REST, AWS Glue, Unity Catalog, Hive Metastore and others; no DuckLake reader (issue #103709 open since 2026-04-29, no pull request)                   | bridge required: exported Parquet files or Arrow through DuckDB |
| HA stream tables and Orca stream graphs            | No stateful stream-graph runtime with replay; Kafka table engine is at-least-once                                                                                                                                                                                                 | does not qualify                                                |
| CDC into PKEY with partial column update           | Kafka and database engines; no primary-key partial-update table in the PKEY sense                                                                                                                                                                                                 | does not qualify                                                |
| IOT latest value, IMOLTP, TextDB, VectorDB         | Not an OLTP store; latest-value state, text retrieval and vector retrieval are not the same engines                                                                                                                                                                               | does not qualify                                                |
| Manifest transaction for export                    | Atomicity at one insert into one partition of one MergeTree table; multi-statement transactions experimental; no cross-table commit                                                                                                                                               | does not qualify; warm-back from the lake is not transactional  |
| One OIDC identity, policy as code to native grants | JWT/JWKS server authentication (`user_directories.jwt`) documented from 26.4 for ClickHouse Cloud and ClickHouse Private; Cloud changelog 2026-09-08 lists it GA on the Enterprise plan; the client reference says server JWT authorization is only available in ClickHouse Cloud | gate: edition and role-claim compilation                        |

### Bridge from DuckLake

DuckLake keeps its catalog in PostgreSQL and its data in Parquet files with DuckLake metadata;
ClickHouse has no DuckLake table function, database engine or DataLakeCatalog source. The bridge
is therefore either the exported Parquet files read through the `s3` table function, or an Arrow
export through DuckDB (the lake's native reader) uploaded to ClickHouse. Both read a snapshot chosen
by the exporter or the DuckDB session, so the snapshot id remains the lake's cursor and ClickHouse
holds no snapshot-aware view. Iceberg with Lakekeeper would have a native read path through the
Iceberg REST catalog; that path belongs to the Iceberg fallback lake format, not to DuckLake.

### Semantics

ClickHouse in this role holds the OLAP interval's tables as a serving store loaded by warm-back
from the lake, or by export from the OLAP source when it is the holder. The two authorities by
interval, the one-way export and warm-back, and the DR-0059 semantics kept by DR-0060 do not
change. When ClickHouse replaces the DolphinDB OLAP engine because DolphinDB failed a gate, only
the holder of the OLAP tables changes; the service window's intraday path stays in DolphinDB.

## Decisions

- **Fallback scope is the OLAP layer only.** ClickHouse is not adopted as the warehouse, the stream
  runtime, the ingest point or the OLTP store; DR-0060's ruling on those roles stays.
- **Same gates.** The ClickHouse route is admitted only after the gates below measure, as the
  DolphinDB route is. No gate is measured by this Change, and the record says so.
- **One bridge, chosen by the exporter Change.** The exporter Change that builds the lake-side
  Arrow pull names whether the ClickHouse bridge reads exported Parquet or Arrow through DuckDB;
  the record does not pick one before a measurement.

## Gates and unmeasured items

| Gate                                                           | State        | What proves it                                                           |
| -------------------------------------------------------------- | ------------ | ------------------------------------------------------------------------ |
| Arrow pull and upload speed; DECIMAL128 and naive timestamps   | not measured | a loopback run as in the DolphinDB gate                                  |
| JWT/OIDC on the edition deployed, and role-claim compilation   | not measured | a token from the repository identity provider mapped to roles and grants |
| DuckLake bridge (Parquet through `s3` or Arrow through DuckDB) | not measured | a snapshot round trip with checksums                                     |
| Cross-host object-storage latency                              | not measured | a run across hosts, not loopback                                         |
| Replication and HA under the OLAP load                         | not measured | a node crash drill on ReplicatedMergeTree with Keeper                    |
| Licence billing for the edition that carries JWT               | not measured | the vendor's quote or the open-source build check                        |

## Risks / Trade-offs

- **A fallback that reads as a second warehouse.** A reader may take "ClickHouse fallback" for
  adoption of a second warehouse; DR-0061 scopes it to the OLAP layer and DR-0060's rejected
  alternative stays.
- **JWT authentication may need the commercial edition.** The documentation places JWT
  authentication on Cloud and Private and lists it GA on the Enterprise plan for Cloud; if the
  open-source build does not carry it, the fallback route needs the commercial edition or
  another identity route, which the licence gate measures.
- **The DuckLake bridge is a copy, not a snapshot-aware read.** Exported Parquet or an Arrow export
  through DuckDB gives a point-in-time read with no time travel inside ClickHouse; the snapshot
  id is kept in the lake's record.
- **No multi-table transaction.** A warm-back that writes several ClickHouse tables cannot commit
  them together; the exporter Change must order writes and make them idempotent by the high-water
  mark.
- **DR-0060 stays partly in force.** A reader reads the mark on its ClickHouse bullet together with
  DR-0061; the rest of DR-0060 is unchanged.

## Change sequence

| Step | Change                                           | Lands                                                                         |
| ---- | ------------------------------------------------ | ----------------------------------------------------------------------------- |
| 1    | `clickhouse-olap-fallback-evaluation` (this)     | DR-0061, the mark on DR-0060, the index row and the research note sentence    |
| 2    | The ClickHouse gate Change (when the owner asks) | the gates above, recorded in a decision record                                |
| 3    | The exporter Change                              | names the DuckLake bridge it uses; covers warm-back to either OLAP holder     |
| 4    | The `data-platform` delta Change                 | names the OLAP holder after the gates; DolphinDB stays the primary until then |

## Verification

- This Change sets `skip_specs: true` in `.openspec.yaml` because it records an evaluation and
  changes no requirement; `openspec validate --all --strict --json` passes with no delta spec.
- The record form is checked by the repository's documentation checks: five sections in order,
  the front matter keys in order, `updates` on DR-0061 and `updated_by` on DR-0060, one mark on
  the replaced bullet with its link, and the index rows in `docs/decisions/README.md`.
- The Change cites `DR-0060` and `DR-0061`; the record's identifier names the Change.
- `ethos lane format --check` passes on the changed Markdown files.
