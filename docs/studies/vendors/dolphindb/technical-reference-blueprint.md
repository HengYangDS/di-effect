---
Status: stable
Date: 2026-04-14
---

# Implementation Core: Reference Blueprint

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## DDB-05.02 Reference Implementation Blueprint

### DDB-05.02.01 Cluster layers

- Control plane: controller HA with agent daemons.
- Data plane: data nodes for DFS partitions and recompute.
- Compute plane: compute nodes for high concurrency and streaming.
- Job plane: batch worker pool for long-running tasks.

### DDB-05.02.02 Typical pipeline

- Ingest: external sources to plugins/APIs to Raw Zone.
- Clean: schema normalization to Clean Zone.
- Feature: batch backfill + streaming to Feature Zone.
- Serving: API/subscription to strategy and risk consumers.

### DDB-05.02.03 Real-time and batch alignment

- Real-time chain for signals and monitoring.
- Offline chain for backtests and verification.
- Replay aligns batch and streaming logic to reduce dual code paths.