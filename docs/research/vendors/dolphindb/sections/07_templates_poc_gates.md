# 07 Core Templates: POC Gates

## 7.4 L1 SLA Implementation Checklist (Centralized, non-colo)

### Data path and table strategy

- Separate tick/snapshot/minute tables; append to minute_base + minute_patch and expose a merged view.
- Normalize event_time/ingest_time with strict window and watermark control.
- Low-latency engine for L1 hot path; unified batch/stream for L2/L3 corrections.

### Resources and isolation

- Dedicated compute and write paths for hot path; avoid contention with research/backfills.
- Compute nodes for high concurrency; data nodes protect ingest and storage.
- HA for critical stream tables and resilient subscriptions.

### Monitoring and health snapshots

- Track p99 end-to-end latency, publish_delay, backlog, watermark lag.
- Data map shows latest health score and status; time series stay in monitoring.
- Quality and patch status must be traceable and auditable.

### POC acceptance gates

- Use the quantified thresholds in 7.5 for L1/L2/L3 acceptance.
- Validate incremental enrichment, patch, and PIT replay consistency.

## 7.5 POC Acceptance Template (Quantified Metrics)

### Performance and latency

| Metric | Target | Notes |
| --- | --- | --- |
| Tick/snapshot/minute E2E P99 | <= 5s | event_time -> publish |
| Tick/snapshot/minute E2E P95 | <= 2s | core trading hours |
| Minute publish_delay P99 | <= 5s | minute_end -> publish |
| Patch backlog | <= 100k rows (gold) | aligned with L1 threshold |
| Watermark lag P99 | <= 2s | default watermark |

### Throughput and mixed workload

| Metric | Target | Notes |
| --- | --- | --- |
| Tick ingest throughput | peak target | baseline to business peak |
| Snapshot ingest throughput | peak target | same baseline |
| Research concurrency | no impact on L1 P99 | isolation proof |

### Correctness and governance

| Metric | Target | Notes |
| --- | --- | --- |
| PIT reconciliation diff | <= 0.5% | sampled windows |
| quality.pass | true | critical checks |
| lineage coverage | >= 0.95 | gold data |
| audit events | complete | runtime/degrade/patch |

### Availability and recovery

| Metric | Target | Notes |
| --- | --- | --- |
| Availability | >= 99.9% | trading hours |
| HA failover | <= 60s | controller + stream table |
| Backfill runtime | <= 30 min | typical 1h window |

### Deliverables

- SLA dashboards + raw monitoring exports.
- Patch/backfill logs and reconciliation reports.
- Data map snapshot (health fields).
- Isolation and concurrency test report.
- Evidence pack artifacts follow 9.1.

## 7.6 POC Test Scenario Matrix

### Coverage matrix

| Scenario | Datasets | Load | Key validation |
| --- | --- | --- | --- |
| L1 hot path | tick/snapshot/minute | peak ingest + realtime agg | P99 target per 7.5, watermark lag |
| L2 incremental enrich | news/analyst | nearline cadence (see governance 6.7) | patch consistency |
| L3 PIT archive | fundamentals/daily | nightly backfills | PIT diff |
| Mixed workload | L1 + research | concurrent queries | L1 latency stability |

### Failure and degradation tests

- Upstream delay: 1-3 minute delay to validate patch and degrade logic.
- Node restarts: data/compute node restart with recovery timing.
- Resource contention: batch query stress to verify L1 protection.
