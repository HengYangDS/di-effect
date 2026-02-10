# 01 Overview and Fit

## 1.1 Executive Summary

- Fit: DolphinDB is strong as a centralized quant data platform base; the L1 SLA target requires low-latency engine licensing, dedicated resources, and strict watermark and patch controls (see 7.5).
- L1 hot path: Stream tables plus time-series engines are capable, but P99 end-to-end latency and backpressure must be validated.
- L2/L3: Unified batch and stream, OLAP/TSDB, and PIT processing align well with factor scale and backfills.
- Governance and ecosystem: ACL/SSO are mature; lineage/data map/quality need external tooling or in-house extensions.
- Next step: Run a POC gated on L1/L2/L3 acceptance thresholds and mixed workload behavior before scaling (see 7.5).

## 1.2 Version Baseline and Sources

- Server version: 3.00.4 (Release date: 2025-09-05).
- Compatibility level: Level 2 (compatible with 3.00.3).
- Milestones: CEP in 3.00.0; Streaming SQL in 3.00.4.
- Sources: Official documentation and release notes (see References).

## 1.3 Core Capability Landscape

### Positioning and system traits

- Real-time analytics and streaming platform on a high-performance time-series database.
- High-throughput ingest, fast queries, distributed parallel compute, low-latency streaming.
- ACID transactions with snapshot isolation.
- HA options for controllers, data nodes, and clients.

### Distributed architecture

- Shared-nothing with a logical DFS.
- Controller manages chunk metadata, replicas, and versions.
- Roles: controller, agent, data node (storage + compute), compute node (compute-only).

### Storage engines

- OLAP: large analytical scans.
- TSDB: time-series workloads with balanced write/query performance.
- VectorDB: vector similarity search.
- PKEY: frequent updates and key lookups.
- IMOLTP: low-latency OLTP (memory-bound).
- TextDB: text and log analytics.

### Partitioning

- RANGE, HASH, VALUE, LIST; COMPO for 2-3 dimensions.
- Benefits: pruning, simpler maintenance, parallel execution.

### Query and APIs

- DolphinScript with SQL-92 compatible syntax.
- Python integration for query workflows.
- Vectorized execution and query optimization.

### Ingest and operations

- loadText/ploadText/loadTextEx for batch import.
- Partition-level backup and restore.
- Monitoring controls, batch job isolation, graceful shutdown.

### Clients and ecosystem

- VS Code extension, GUI, and Web clients.
- Python/Java/C++/C#/R/JavaScript, JDBC, REST/Web API, ODBC.
- Plugins: Kafka/MQTT/ZeroMQ, AWS/HDFS/MySQL/ODBC/Kdb+, Arrow/Parquet/HDF5.
- AI DataLoader for factor and training data.

## 1.4 Streaming and Unified Batch

### Streaming engines

- Time-Series Engine, Daily Time-Series Engine, Session Window Engine.
- Cross-Sectional Engine, Reactive State Engine, Anomaly Detection Engine.

### Join engines

- Asof, window, equi, lookup, left-semi join engines.
- Batch SQL supports `aj` (asof join) and window joins.

### Streaming SQL

- Continuous queries with incremental computation.
- Full SQL clauses (SELECT/WHERE/JOIN/ORDER BY).

### CEP and unified batch/stream

- CEP for event pattern matching across multiple event types.
- Unified batch/stream framework via replay and shared logic.

### Streaming HA

- Pub/Sub/Broker architecture with Raft replication.
- Multi-replica fault tolerance for continuous service.

## 1.5 Release Notes Highlights (Server 3.00.4)

### New features

- MCP Server support (including Dify integration and clustered deployment).
- HTTP SSO support with `oauthAllowPasswordLoginNodes`.
- Low-latency engine license control.
- New functions: `attributeTypes`, `histogram`, and related helpers.
- Expanded FICC pricing and curve construction functions.

### Improvements

- `subscribeTable` thread allocation tuning.
- `createCrossSectionalEngine` supports columnar tuples.
- Orca stream table permissions and cross-cluster subscription enhancements.
- Partition pruning and TIMESTAMP partition query optimizations.

### Fixes

- Reactive State Engine low-latency write crash.
- TSDB crash when `sortKey` is SYMBOL.
- Streaming SQL camelCase parsing error.
- WebSocket subscription pushing empty results.

### Recent milestones (3.00.0-3.00.3)

- 3.00.3: access control parameters, `histogram`, `attributeTypes`.
- 3.00.2: script logging controls, `gmd5/rowGmd5`.
- 3.00.1: `getDBAccess/getTableAccess`, `hmac`, window function enhancements.
- 3.00.0: migration backup/restore settings, risk metrics functions.

## 1.6 SDK and Plugin Updates

- Python API 3.0.4: `SimpleDBConnectionPool`, Orca stream table writes, reconnect and logging improvements.
- Java API 3.00.4: `StreamingSQLClient`, MTW for Orca stream tables, vector creation and base type writes.
- Plugins 3.00.0: Kafka SSL auth, AWS S3 private endpoints, httpClient `httpPut`/`httpDelete`, kdb+ nested list and compression.

## 1.7 Compatibility and Upgrade Risks (Server 3.00.4)

### SQL and semantic changes

- GROUP BY aliases must be defined in GROUP BY.
- Matrix-to-table column names now use variable name prefixes.
- `toJson` matrix name field behavior adjusted.

### Type and function behavior

- `string/symbol/blob` return same shapes for table/tuple/dict.
- `string` no longer supports array vectors.
- `all/any` semantics adjusted for row/column.
- `iif` requires matching true/false types.
- DECIMAL matrix functions return matrices.

### Orca and streaming changes

- Orca APIs remove `capacity:size`.
- `dropStreamGraph` does not drop stream tables unless `includeTables=true`.
- HA stream tables forbid `undef`.

### Other compatibility notes

- `unifiedExpr` parameter limit is 1024.
- `objectComponent` returns left/operator/right.
- `loadText` parses boolean empty values as null.
- `enlist/flatten` dictionary behavior updated.

## 1.8 Quant Data Platform Fit

### Strengths

- Time-series storage and queries: TSDB + partition pruning + asof/window joins.
- Real-time compute: streaming engines with Streaming SQL and CEP.
- Unified batch/stream: replay + Reactive State Engine.
- Multi-model expansion: VectorDB/TextDB/IMOLTP for specific workloads.

### Constraints and risks

- Low-latency engine requires licensing.
- 3.00.4 compatibility changes require regression testing.
- Plugins and SDKs need coordinated binary upgrades.
- Ecosystem lock-in and integration cost must be assessed.

### Layer mapping

| Layer | Capabilities | Fit | Notes |
| --- | --- | --- | --- |
| L1 (target per 7.5) | Streaming engines + stream tables + TSDB | Conditional | Needs low-latency license, dedicated compute, strict watermarks |
| L2 (1-5 min) | Streaming SQL + join engines + OLAP | High | Good for incremental news/analyst pipelines |
| L3 (T+0/T+1) | OLAP/TSDB + batch jobs | High | PIT alignment and archival are strong |
