# 01 Overview and Fit: Capability Landscape

## 1.3 Core Capability Landscape

### 1.3.1 Positioning and system traits

- Real-time analytics and streaming platform on a high-performance time-series database.
- High-throughput ingest, fast queries, distributed parallel compute, low-latency streaming.
- ACID transactions with snapshot isolation.
- HA options for controllers, data nodes, and clients.

### 1.3.2 Distributed architecture

- Shared-nothing with a logical DFS.
- Controller manages chunk metadata, replicas, and versions.
- Roles: controller, agent, data node (storage + compute), compute node (compute-only).

### 1.3.3 Storage engines

- OLAP: large analytical scans.
- TSDB: time-series workloads with balanced write/query performance.
- VectorDB: vector similarity search.
- PKEY: frequent updates and key lookups.
- IMOLTP: low-latency OLTP (memory-bound).
- TextDB: text and log analytics.

### 1.3.4 Partitioning

- RANGE, HASH, VALUE, LIST; COMPO for 2-3 dimensions.
- Benefits: pruning, simpler maintenance, parallel execution.

### 1.3.5 Query and APIs

- DolphinScript with SQL-92 compatible syntax.
- Python integration for query workflows.
- Vectorized execution and query optimization.

### 1.3.6 Ingest and operations

- loadText/ploadText/loadTextEx for batch import.
- Partition-level backup and restore.
- Monitoring controls, batch job isolation, graceful shutdown.

### 1.3.7 Clients and ecosystem

- VS Code extension, GUI, and Web clients.
- Python/Java/C++/C#/R/JavaScript, JDBC, REST/Web API, ODBC.
- Plugins: Kafka/MQTT/ZeroMQ, AWS/HDFS/MySQL/ODBC/Kdb+, Arrow/Parquet/HDF5.
- AI DataLoader for factor and training data.
