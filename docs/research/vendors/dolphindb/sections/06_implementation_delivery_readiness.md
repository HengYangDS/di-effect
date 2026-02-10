# 06 Implementation Delivery Readiness

## 6.1 Anti-Patterns and No-Go Zones

- Unpartitioned massive tables queried directly.
- Streaming and batch backfills sharing the same resource pool.
- Real-time paths without idempotency guarantees.
- Critical stream tables without HA.

## 6.2 Cost and Capacity Model (Simplified)

### Cost components

- Storage: raw + clean + feature layers.
- Compute: batch jobs + streaming + queries.
- Replication: DFS replica overhead.

### Capacity estimation

- Storage: daily increment * retention window.
- Compute: peak QPS and streaming throughput sizing.

## 6.3 Organizational RACI

- Data team: modeling and quality standards.
- Platform team: cluster operations and performance.
- Quant team: factor logic and downstream consumption.
- Security team: access policy and audit controls.

### Responsibility matrix (simplified)

| Role | L1 | L2 | L3 | Notes |
| --- | --- | --- | --- | --- |
| Platform | SLA/resources | orchestration/stability | archive/replay | shared runbooks |
| Data engineering | capture/processing | patch/clean | PIT/CDC | data correctness |
| Research/analysis | validation/feedback | quality acceptance | factor validation | business sign-off |
| Operations | monitoring/alerts | monitoring/alerts | monitoring/alerts | on-call coverage |

## 6.4 Tactical Delivery Plan (Template)

### Milestones (8-12 weeks)

- W1-W2: requirements lock, data inventory, version and license decision.
- W3-W4: cluster + partition strategy + ingest pipelines.
- W5-W6: batch processing and factor backfills + baseline performance.
- W7-W8: streaming + batch/stream alignment + Streaming SQL/CEP validation.
- W9-W10: monitoring/permissions/backup + DR drills.
- W11-W12: canary cutover + production acceptance.

### Weekly deliverables

- Design docs and review records.
- Baseline performance reports.
- Compatibility and upgrade checklist.
- POC acceptance sheet and regression results.

## 6.5 Schema and Script Standards

### Schema conventions

- `ts` is the primary time column with consistent naming.
- `sym` uses standardized symbol encoding.
- Preserve raw fields alongside normalized fields.

### Script and job conventions

- Batch jobs run in batch pools.
- Streaming logic must be replayable.
- Job names include data domain and version.

## 6.6 Baseline Load Test Plan

### Ingest baseline

- Single-day tick ingestion.
- Multi-day partition imports.

### Query baseline

- P95 for asof joins.
- P95 for time-window aggregates.

### Streaming baseline

- End-to-end lag.
- Backlog handling capacity.

## 6.7 Canary and Rollback Playbook

### Canary strategy

- Cut low-frequency data and non-core strategies first.
- Expand after stability proof.

### Rollback strategy

- Roll back within compatibility constraints.
- Keep a dual-write window for safety.

## 6.8 Key Acceptance Metrics

- Ingest throughput (rows/s, MB/s).
- Query latency (P95/P99).
- Stream latency (end-to-end lag).
- Failover time.
- Resource utilization.

## 6.9 Follow-on Optimizations

- Push complex factor compute into streaming engines.
- Use VectorDB/TextDB for specialized retrieval.
- Tune partitions and indexes to reduce full scans.
