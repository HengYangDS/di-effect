# 04 Governance and Quality

## 4.1 Data Lifecycle and Storage Tiers

### Tiering strategy

- Hot: L1/L2 near-term window, low latency, resident in TSDB/OLAP.
- Warm: L2/L3 mid-term history for research and backtests.
- Cold: L3 long-term archives in object storage for audit and replay.

### Retention and archival

- Raw data retention is independent of features and factors.
- Partition-level backup and migration avoid full-database moves.
- Cold data managed via external object storage and plugin workflows.
- Retention governed by `lifecycle.retention_days` and `lifecycle.archive_uri`.
- PIT archive consistency checks required before archival.

## 4.2 Data Consistency and Quality

- Data contracts: standardized fields and time semantics.
- Type and null rules are explicit and enforced.
- Dimension and fact keys are consistent.
- Raw data is immutable; clean zones support correction and recompute.
- Streaming and replay paths must be idempotent.
- Metadata registration and versioning enable traceability.

## 4.3 Capacity Planning and Performance Baselines

- Estimate 12-24 month growth from daily increments.
- Partition design focuses on query pruning.
- Model peak streaming throughput and batch query concurrency separately.
- Baselines: ingest rows/s and MB/s, query P50/P95/P99, end-to-end lag, concurrency mix.

## 4.4 Reliability, Operations, and Recovery Drills

- Raft HA for critical stream tables.
- Controller/data node redundancy.
- Partition backups with metadata protection.
- Regular restore drills and replay-based recovery.
- Upgrades and rollbacks must respect compatibility levels.

## 4.5 Security and Access Governance

- OAuth SSO as the unified entry point.
- Role separation and least-privilege access.
- Batch and interactive queries are isolated.
- Security policies integrated with audit logs.
