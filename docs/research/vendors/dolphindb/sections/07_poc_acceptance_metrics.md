# 07 Core Templates: POC Acceptance Metrics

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
