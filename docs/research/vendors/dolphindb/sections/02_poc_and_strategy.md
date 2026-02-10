# 02 POC and Strategy

## 2.1 POC Validation Checklist

- Ingest throughput: multi-TB tick/bar import rate and compression ratio.
- Query patterns: `aj`/window joins, multi-table joins, window aggregates.
- Real-time latency: end-to-end latency and subscription throughput.
- Mixed workload: research queries + streaming + backfill concurrency.
- Failure recovery: Raft HA failover and recovery time.
- Python/Java APIs: write and subscription consistency.
- Use 7.5 for quantified acceptance thresholds and 9.1 for the evidence pack.

### 2.1.1 5s SLA gates

- Use acceptance thresholds in 7.5 for L1 end-to-end latency.
- Validate backpressure and watermarks for throughput and latency stability.
- Validate patch/backfill behavior on read-side consistency.
- Validate isolation under concurrent research queries.

## 2.2 Learning Path

1. Architecture overview: About + Distributed Architecture + Multi-Model.
2. Deployment and configuration: standalone/cluster + configuration basics.
3. Data modeling: partitioning + database operations.
4. Streaming: engines + Streaming SQL + CEP.
5. Operations: backup/restore + monitoring + batch job management.
6. Ecosystem: API/Plugins + AI DataLoader.

## 2.3 Forward Plan

- Confirm target version and license scope, especially the low-latency engine.
- Define upgrade and rollback strategy with graceful shutdown.
- Establish POC baselines and acceptance thresholds (throughput/latency/consistency).
- Validate integration paths (Kafka/REST/ODBC/object storage).

## 2.4 Full-Potential Strategy for Quant Platforms

### Scenario layers and engine matching

- Market data time series: TSDB + composite partitioning (date + symbol).
- Cross-sectional factors: OLAP + Cross-Sectional Engine.
- Real-time factors and signals: Reactive State Engine + Streaming SQL.
- Event-driven strategies: CEP + Streaming SQL.
- Low-latency OLTP-like workloads: IMOLTP or PKEY (based on update patterns).
- Research and search: VectorDB/TextDB for vector or text analytics.

### Data modeling and partitioning

- Base fact tables use time + symbol composite partitions for pruning.
- High-frequency tick/order flows in TSDB; low-frequency wide tables in OLAP.
- Dimension and mutable state use PKEY with CDC as needed.
- Normalize time fields to avoid multi-timezone ambiguity.

### Unified batch/stream compute

- Research phase: batch logic to reproduce factor calculations.
- Production phase: migrate logic into Reactive State Engine.
- Backtest consistency: align via historical replay.

### Real-time pipeline

- Ingest via streaming pub/sub into stream tables.
- Real-time aggregation via time-series or session engines.
- Real-time alignment via asof/window joins.
- Publish to downstream consumers by subscription.

### Distributed topology

- Controller HA and DFS replication for metadata integrity.
- Data nodes for storage and compute; compute nodes for high concurrency.
- Dedicated batch pools to isolate long-running jobs.

### API and ecosystem

- Python/Java as primary entry points for research and trading.
- Kafka/MQTT/HTTP plugins for data sources and outbound feeds.
- AI DataLoader for factor and model training pipelines.

### Governance and operations

- Partition-level backup and restore with monitoring.
- SSO/OAuth for unified authentication and RBAC.
- Configuration change control aligned with compatibility levels.

### Performance and reliability

- Partition pruning is the primary optimization target.
- Separate streaming from batch jobs to reduce interference.
- Critical stream tables use Raft HA.

### Capability roadmap

1. Base layer: ingest + TSDB/OLAP + partitioned queries.
2. Advanced layer: streaming engines + unified batch/stream.
3. Ecosystem layer: plugins/APIs + monitoring + backup + SSO.
4. Deepening layer: CEP/VectorDB/TextDB + AI DataLoader.
