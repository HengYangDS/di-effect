# 03 Architecture and Models: Reference Architecture

## 3.1 Reference Architecture and Data Flow

### 3.1.1 Data zones

- Raw Zone: raw market/trade/order feeds with minimal transformation.
- Clean Zone: normalized fields, unified timezones, and sampling.
- Feature Zone: factors and features with batch/stream consistency.
- Serving Zone: strategy, risk, backtest, and analytics services.

### 3.1.2 Real-time path

- Market data -> stream tables -> streaming engines -> real-time factor/signal tables.
- Real-time joins align with reference data before publishing.
- Critical stream tables use Raft HA for continuity.

### 3.1.3 Batch path

- Historical tables -> batch pool -> factor backfills -> feature store.
- Historical replay aligns with streaming logic to avoid dual code paths.

### 3.1.4 Interfaces

- Research: Python/Java APIs for batch access and analysis.
- Production: subscriptions and REST/JDBC for downstream systems.
- Training: AI DataLoader for model training and evaluation.

### 3.1.5 Cluster topology

- Controller HA with DFS replication.
- Data nodes for storage and recomputation.
- Compute nodes for high-concurrency queries and streaming.
- Batch pools for long-running jobs.
