---
Status: stable
Date: 2026-04-14
---

# Overview and Fit: Streaming and Unified Batch

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## DDB-01.04 Streaming and Unified Batch

### DDB-01.04.01 Streaming engines

- Time-Series Engine, Daily Time-Series Engine, Session Window Engine.
- Cross-Sectional Engine, Reactive State Engine, Anomaly Detection Engine.

### DDB-01.04.02 Join engines

- Asof, window, equi, lookup, left-semi join engines.
- Batch SQL supports `aj` (asof join) and window joins.

### DDB-01.04.03 Streaming SQL

- Continuous queries with incremental computation.
- Full SQL clauses (SELECT/WHERE/JOIN/ORDER BY).

### DDB-01.04.04 CEP and unified batch/stream

- CEP for event pattern matching across multiple event types.
- Unified batch/stream framework via replay and shared logic.

### DDB-01.04.05 Streaming HA

- Pub/Sub/Broker architecture with Raft replication.
- Multi-replica fault tolerance for continuous service.