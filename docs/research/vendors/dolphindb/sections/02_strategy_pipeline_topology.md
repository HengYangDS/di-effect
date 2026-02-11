# 02 POC and Strategy: Full-Potential Strategy (Pipeline and Topology)

## 2.7 Real-Time Pipeline and Distributed Topology

### 2.7.1 Real-time pipeline

- Ingest via streaming pub/sub into stream tables.
- Real-time aggregation via time-series or session engines.
- Real-time alignment via asof/window joins.
- Publish to downstream consumers by subscription.

### 2.7.2 Distributed topology

- Controller HA and DFS replication for metadata integrity.
- Data nodes for storage and compute; compute nodes for high concurrency.
- Dedicated batch pools to isolate long-running jobs.
