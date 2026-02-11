# 01 Overview and Fit: Streaming and Unified Batch

## 1.4 Streaming and Unified Batch

### 1.4.1 Streaming engines

- Time-Series Engine, Daily Time-Series Engine, Session Window Engine.
- Cross-Sectional Engine, Reactive State Engine, Anomaly Detection Engine.

### 1.4.2 Join engines

- Asof, window, equi, lookup, left-semi join engines.
- Batch SQL supports `aj` (asof join) and window joins.

### 1.4.3 Streaming SQL

- Continuous queries with incremental computation.
- Full SQL clauses (SELECT/WHERE/JOIN/ORDER BY).

### 1.4.4 CEP and unified batch/stream

- CEP for event pattern matching across multiple event types.
- Unified batch/stream framework via replay and shared logic.

### 1.4.5 Streaming HA

- Pub/Sub/Broker architecture with Raft replication.
- Multi-replica fault tolerance for continuous service.
