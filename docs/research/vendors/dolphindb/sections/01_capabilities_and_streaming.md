# 01 Overview and Fit: Capabilities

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
