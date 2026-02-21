# 01 Overview and Fit: Capability Landscape

- **Last Updated**: 2026-02-20

______________________________________________________________________

## DDB-01.03 Core Capability Landscape

### DDB-01.03.01 Positioning and system traits

- Real-time analytics and streaming platform on a high-performance time-series database.
- High-throughput ingest, fast queries, distributed parallel compute, low-latency streaming.
- ACID transactions with snapshot isolation.
- HA options for controllers, data nodes, and clients.

### DDB-01.03.02 Distributed architecture

- Shared-nothing with a logical DFS.
- Controller manages chunk metadata, replicas, and versions.
- Roles: controller, agent, data node (storage + compute), compute node (compute-only).

### DDB-01.03.03 Storage engines

- OLAP: large analytical scans.
- TSDB: time-series workloads with balanced write/query performance.
- VectorDB: vector similarity search.
- PKEY: frequent updates and key lookups.
- IMOLTP: low-latency OLTP (memory-bound).
- TextDB: text and log analytics.

### DDB-01.03.04 Partitioning

- RANGE, HASH, VALUE, LIST; COMPO for 2-3 dimensions.
- Benefits: pruning, simpler maintenance, parallel execution.

### DDB-01.03.05 Query and APIs

- DolphinScript with SQL-92 compatible syntax.
- Python integration for query workflows.
- Vectorized execution and query optimization.

### DDB-01.03.06 Ingest and operations

- loadText/ploadText/loadTextEx for batch import.
- Partition-level backup and restore.
- Monitoring controls, batch job isolation, graceful shutdown.

### DDB-01.03.07 Clients and ecosystem

- VS Code extension, GUI, and Web clients.
- Official APIs, connectors, and plugin catalog per DDB-03.09 in `docs/research/vendors/dolphindb/sections/03_ecosystem_integrations.md`.
