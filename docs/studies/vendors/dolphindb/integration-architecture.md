---
Status: stable
Date: 2026-04-14
---

# Architecture and Models: Reference Architecture

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## DDB-03.01 Reference Architecture and Data Flow

### DDB-03.01.01 Data zones

- Raw Zone: raw market/trade/order feeds with minimal transformation.
- Clean Zone: normalized fields, unified timezones, and sampling.
- Feature Zone: factors and features with batch/stream consistency.
- Serving Zone: strategy, risk, backtest, and analytics services.

### DDB-03.01.02 Real-time path

- Market data to stream tables to streaming engines to real-time factor/signal tables.
- Real-time joins align with reference data before publishing.
- Critical stream tables use Raft HA for continuity.

### DDB-03.01.03 Batch path

- Historical tables to batch pool to factor backfills to feature store.
- Historical replay aligns with streaming logic to avoid dual code paths.

### DDB-03.01.04 Interfaces

- Research: Python/Java APIs for batch access and analysis.
- Production: subscriptions and REST/JDBC for downstream systems.
- Training: AI DataLoader for model training and evaluation.

### DDB-03.01.05 Cluster topology

- Controller HA with DFS replication.
- Data nodes for storage and recomputation.
- Compute nodes for high-concurrency queries and streaming.
- Batch pools for long-running jobs.