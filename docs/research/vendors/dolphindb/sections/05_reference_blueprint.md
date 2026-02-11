# 05 Implementation Core: Reference Blueprint

## 5.2 Reference Implementation Blueprint

### 5.2.1 Cluster layers

- Control plane: controller HA with agent daemons.
- Data plane: data nodes for DFS partitions and recompute.
- Compute plane: compute nodes for high concurrency and streaming.
- Job plane: batch worker pool for long-running tasks.

### 5.2.2 Typical pipeline

- Ingest: external sources -> plugins/APIs -> Raw Zone.
- Clean: schema normalization -> Clean Zone.
- Feature: batch backfill + streaming -> Feature Zone.
- Serving: API/subscription -> strategy and risk consumers.

### 5.2.3 Real-time and batch alignment

- Real-time chain for signals and monitoring.
- Offline chain for backtests and verification.
- Replay aligns batch and streaming logic to reduce dual code paths.
