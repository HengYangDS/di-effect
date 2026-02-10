# 03 Architecture and Models

## 3.1 Reference Architecture and Data Flow

### Data zones

- Raw Zone: raw market/trade/order feeds with minimal transformation.
- Clean Zone: normalized fields, unified timezones, and sampling.
- Feature Zone: factors and features with batch/stream consistency.
- Serving Zone: strategy, risk, backtest, and analytics services.

### Real-time path

- Market data -> stream tables -> streaming engines -> real-time factor/signal tables.
- Real-time joins align with reference data before publishing.
- Critical stream tables use Raft HA for continuity.

### Batch path

- Historical tables -> batch pool -> factor backfills -> feature store.
- Historical replay aligns with streaming logic to avoid dual code paths.

### Interfaces

- Research: Python/Java APIs for batch access and analysis.
- Production: subscriptions and REST/JDBC for downstream systems.
- Training: AI DataLoader for model training and evaluation.

### Cluster topology

- Controller HA with DFS replication.
- Data nodes for storage and recomputation.
- Compute nodes for high-concurrency queries and streaming.
- Batch pools for long-running jobs.

## 3.2 Data Model Templates and Partitioning

- Tick: `ts, sym, price, size, side, exch, seq` (TSDB; date VALUE/RANGE + sym HASH).
- Bar: `ts, sym, open, high, low, close, volume, vwap` (TSDB or OLAP; date VALUE + sym HASH).
- Order book: `ts, sym, bid_px[], bid_sz[], ask_px[], ask_sz[]` (TSDB; date + sym).
- Reference/dimension: `sym, exch, asset_class, tick_size, multiplier` (PKEY or OLAP; sym HASH).
- Factors: `ts, sym, factor_*, meta` (OLAP; date + sym).
- Positions/risk: `ts, sym, qty, cost, pnl, risk_*` (PKEY or OLAP; date + account HASH).

## 3.3 Streaming Compute Patterns

- Real-time aggregation: stream table -> time-series/session engine -> bar/metric streams.
- Cross-sectional factors: stream table -> cross-sectional engine -> factor snapshots.
- Real-time joins: market stream + reference table -> asof/window join -> normalized streams.
- Unified batch/stream: historical replay -> Reactive State Engine -> same outputs.
- CEP patterns: multi-event streams -> CEP rules -> signal outputs.

## 3.4 Performance, Capacity, and Reliability Strategy

- Partition pruning is the primary optimization target.
- Isolate streaming from batch to reduce interference.
- Use compute nodes for high concurrency and streaming.
- Observe: ingest throughput, query P50/P95/P99, end-to-end lag, backlog, and resource usage.
- Reliability: partition-level backups + metadata protection + replay as recovery path.

## 3.5 Security and Governance

- OAuth SSO for unified authentication.
- Role-based permissions and least privilege.
- Isolate batch and interactive workloads to avoid privilege leakage.
- Audit critical data changes.

## 3.6 Delivery Roadmap and Milestones

- Phase 0: assessment and design (data inventory, key queries, SLA targets, license scope).
- Phase 1: base platform (cluster + partition strategy + ingest pipelines).
- Phase 2: batch processing and factor backfills.
- Phase 3: streaming and batch/stream unification.
- Phase 4: governance hardening, monitoring, DR drills.

Note: phases are internal adoption gates for this evaluation; confirm status in SSOT and code.

## 3.7 Acceptance Criteria and Continuous Optimization

- Ingest throughput meets target data scale.
- Query latency meets P95 targets for critical workloads.
- Stream latency is stable end-to-end.
- HA failover does not interrupt service.
- Continuous tuning: partitioning, stream engine parameters, resource isolation.

## 3.8 Decision Matrices

### Engine selection

| Data domain | Characteristics | Recommended engine | Rationale |
| --- | --- | --- | --- |
| Tick/trade/order flow | high throughput, strong time series | TSDB | optimized time-series writes/reads |
| Bars/aggregates | medium frequency, wide tables | TSDB/OLAP | balanced query and aggregation |
| Reference data | frequent updates | PKEY | fast updates and key lookups |
| Low-latency state | low latency, strong consistency | IMOLTP | in-memory OLTP |
| Vector search | embeddings | VectorDB | similarity search |
| Text analytics | events/news | TextDB | full-text query and analysis |

### Partitioning strategy

| Table type | Partition keys | Recommendation |
| --- | --- | --- |
| High-frequency time series | date + sym | VALUE/RANGE (date) + HASH (sym) |
| Aggregate tables | date + sym | VALUE (date) + HASH (sym) |
| Dimension tables | sym | HASH (sym) |
| Portfolio/account | date + account | VALUE (date) + HASH (account) |

### Streaming engine mapping

| Goal | Engine | Trigger |
| --- | --- | --- |
| Fixed-window aggregation | Time-Series Engine | fixed windows |
| Trading-session windows | Daily Time-Series Engine | trading sessions |
| Dynamic session windows | Session Window Engine | inactivity gaps |
| Latest snapshot factors | Cross-Sectional Engine | latest records |
| Unified batch/stream factors | Reactive State Engine | shared batch logic |
| Anomaly detection | Anomaly Detection Engine | rules/metrics |
