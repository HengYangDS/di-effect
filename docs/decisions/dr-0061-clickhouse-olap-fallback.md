---
subject: di-effect:decision:clickhouse-olap-fallback
role: decision
state: canonical
decision_id: DR-0061
decision_status: accepted
date: 2026-12-19
relations:
  current_owner: ../../openspec/specs/data-platform/spec.md
  updates: DR-0060
  updated_by: [DR-0062, DR-0063, DR-0064]
---

# DR-0061: ClickHouse as the Same-Gates Fallback for the OLAP Layer

## Context

DR-0060 made DolphinDB the primary warehouse and compute hub, with its OLAP engine holding long-period aggregates and wide daily or financial tables. Its Alternatives Rejected carried "ClickHouse as the warehouse instead of DolphinDB" as not evaluated: the survey had covered the lakehouse table formats and DolphinDB 3.x, and ClickHouse was named an unevaluated serving-layer alternative behind the same gates, not a rejected one. On 2026-12-19 the owner asked whether ClickHouse could stand as a fallback for DolphinDB and chose an evaluation of ClickHouse as a same-gates fallback for the OLAP layer. This record gives the result of that evaluation, scopes the fallback and leaves the rest of DR-0060 in force. (Replaced by [DR-0064](dr-0064-clickhouse-primary-warehouse-candidate.md).)

## Decision

**ClickHouse is the same-gates fallback for the OLAP layer only.** (Replaced by [DR-0064](dr-0064-clickhouse-primary-warehouse-candidate.md).) If DolphinDB fails a gate that touches the OLAP role, such as licence billing or the OIDC route, long-period aggregates and wide daily or financial tables may be held and served by ClickHouse instead, behind the same gates as DolphinDB: Arrow speed and type fidelity, JWT/OIDC authentication on the edition deployed, the read path from DuckLake, cross-host object-storage latency, HA and the licence. (Replaced by [DR-0064](dr-0064-clickhouse-primary-warehouse-candidate.md).) The two authorities by interval do not change: in this role ClickHouse is the serving store for the OLAP interval, loaded by warm-back from the lake or by export from the OLAP source, and it is never the first landing point for minute-frequency or higher data. (Replaced by [DR-0064](dr-0064-clickhouse-primary-warehouse-candidate.md).)

**What qualifies.** ClickHouse is a column store in the MergeTree family, with materialized views, ReplacingMergeTree for eventual deduplication, TTL and partition operations, storage policies that move parts to an S3 disk, and replication through ReplicatedMergeTree with ClickHouse Keeper; these cover the shape of the OLAP role, including tiered storage for the service window. The open-source distribution is Apache 2.0. Arrow and ArrowStream formats exist for input and output, the Python client returns pandas or Polars DataFrames from Arrow, and types without an Arrow mapping are refused or tagged with the `clickhouse.opaque` extension under `output_format_arrow_unsupported_types`. The `s3` table function reads Parquet files directly, and the `iceberg`, `deltaLake`, `hudi` and `paimon` table functions and the DataLakeCatalog engine read Iceberg, Delta Lake, Hudi and Paimon; DataLakeCatalog covers Iceberg REST, AWS Glue, Unity Catalog, Hive Metastore and other catalogs, none of which is DuckLake.

**What does not qualify.** ClickHouse does not replace the rest of DolphinDB's roles. It has no stateful stream-graph runtime with replay of the kind Orca provides, its Kafka table engine is at-least-once, and it has no HA stream-table entry. It has no general multi-table transaction: atomicity holds for one insert into one partition of one MergeTree table, and multi-statement transactions are experimental, so the two-table manifest commit of the lake-side exporter has no counterpart and a warm-back that writes several tables must be idempotent by the high-water mark. It is not an OLTP store, holds no latest-value state or text and vector retrieval of the IOT, IMOLTP, TextDB and VectorDB kind, and has no partial-column update into a primary-key table of the PKEY kind. "ClickHouse as the warehouse instead of DolphinDB" stays not adopted. (Replaced by [DR-0064](dr-0064-clickhouse-primary-warehouse-candidate.md).)

**The DuckLake bridge.** DuckLake has no native reader in ClickHouse: issue #103709 (opened 2026-04-29) is open with no pull request and no assignee. The bridge is either the exported Parquet files read through the `s3` table function, or an Arrow export through DuckDB, the lake's native reader, uploaded to ClickHouse. (Added to by [DR-0063](dr-0063-ducklake-bridge-arrow-through-duckdb.md).) Both read the snapshot that the exporter or the DuckDB session has chosen, so the snapshot id stays the lake's cursor and ClickHouse holds no snapshot-aware view. Iceberg with Lakekeeper has a native path through the Iceberg REST catalog, and that path belongs to the Iceberg fallback lake format, not to DuckLake.

**Identity and edition.** ClickHouse server JWT authentication is a `jwt` entry under `user_directories`: it checks each token against an identity provider's JWKS, takes roles and grants from token claims, and limits them by a permission-limit user. The setup guide documents it from version 26.4 for ClickHouse Cloud and ClickHouse Private, and the Cloud changelog of 2026-09-08 lists JWT authentication as generally available on the Enterprise plan; the client reference still says server JWT authorization is only available in ClickHouse Cloud. Whether the open-source build carries the same authenticator, and how its ephemeral-user grants compile from the policy-as-code of DR-0059, is a gate and is not measured here.

## Alternatives Rejected

- **ClickHouse as the warehouse instead of DolphinDB.** It has no stream-graph runtime with replay, no HA stream-table entry, no multi-table transaction and no IOT, IMOLTP, TextDB or VectorDB role; the intraday path and the system of record stay with DolphinDB. (Replaced by [DR-0064](dr-0064-clickhouse-primary-warehouse-candidate.md).)
- **ClickHouse as a second authority beside DolphinDB for the OLAP interval.** Two holders of one interval need a conflict rule; the fallback replaces the OLAP holder only when DolphinDB fails a gate and never runs beside it on the same data.
- **Reading DuckLake natively from ClickHouse.** Issue #103709 is open with no pull request, and DuckLake's catalog and snapshot metadata are not a ClickHouse table function or a DataLakeCatalog source; the exported Parquet files or an Arrow export through DuckDB are the bridge.
- **ClickHouse as the stream runtime or the ingest point for minute-frequency and higher data.** Its Kafka engine is at-least-once and it has no stream graph; DR-0060 keeps that path in DolphinDB, and the DR-0059 hot-path fallback of reading the lake directly stays.

## Consequences and Boundary

DR-0060 is updated in part: the ClickHouse bullet in its Alternatives Rejected carries "(Replaced by DR-0061.)" with its link, and the rest of DR-0060 stays in force. The design adds a second column-store holder for the OLAP layer behind the same gates; this record changes no requirement, and the `data-platform` specification still names DolphinDB until the implementing Change lands. (Replaced by [DR-0064](dr-0064-clickhouse-primary-warehouse-candidate.md).)

These gates bound the ClickHouse route and none was measured locally in this evaluation: Arrow pull and upload speed with DECIMAL128 and timezone-naive timestamp fidelity; JWT/OIDC authentication and role-claim compilation on the edition deployed, whether the open-source build, Cloud or Private; the DuckLake bridge through Parquet or Arrow; cross-host object-storage latency; replication and HA under the OLAP load; and licence billing for the edition that carries JWT authentication. (Added to by [DR-0062](dr-0062-clickhouse-gate-measurement.md).)

Left to the owner: whether the ClickHouse route is developed as a parallel gate run beside the DolphinDB gate Change, or kept as a documented fallback until a DolphinDB gate reports. (Replaced by [DR-0064](dr-0064-clickhouse-primary-warehouse-candidate.md).)

## Evidence and Revisit

The repository owner asked on 2026-12-19 whether ClickHouse could be a fallback for DolphinDB and chose the evaluation of ClickHouse as a same-gates fallback for the OLAP layer. (Replaced by [DR-0064](dr-0064-clickhouse-primary-warehouse-candidate.md).) The Change `clickhouse-olap-fallback-evaluation` records the evaluation. This record decides the fallback scope; it does not answer a gate. (Replaced by [DR-0064](dr-0064-clickhouse-primary-warehouse-candidate.md).)

Facts read on 2026-12-19 from the ClickHouse official documentation and changelogs: the 2026 open-source changelog (26.11 stable and 26.8 LTS), the MergeTree storage-policy and tiered-storage pages, the Keeper guide, the Arrow and ArrowStream format reference and the Arrow output-format settings, the Kafka table-engine delivery-semantics page, the transactions and ACID pages, the DataLakeCatalog reference and the catalog support matrix, the JWT authentication setup guide and the Cloud changelog entry of 2026-09-08, and the ClickHouse repository license (Apache 2.0); and the GitHub issue ClickHouse#103709 (open since 2026-04-29, no pull request). Not measured: the gates listed under Consequences and Boundary. (Added to by [DR-0062](dr-0062-clickhouse-gate-measurement.md).) The research note `docs/research/dolphindb-evaluation.md` keeps open question 3 on the fallback path; this record answers it for the OLAP layer only, and the note's paragraph names this record. (Replaced by [DR-0064](dr-0064-clickhouse-primary-warehouse-candidate.md).)

Revisit when a DolphinDB gate reports, in particular the licence or OIDC; when ClickHouse#103709 closes or a ClickHouse release adds a DuckLake reader; when the ClickHouse edition that carries JWT authentication is settled; or when the implementing Changes name the OLAP holder.
