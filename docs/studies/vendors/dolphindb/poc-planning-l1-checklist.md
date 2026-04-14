---
Status: stable
Date: 2026-04-14
---

# Core Templates: POC L1 Checklist

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-03-27

## DDB-07.04 L1 SLA Implementation Checklist (Centralized, non-colo)

### DDB-07.04.01 Data path and table strategy

- Separate tick/snapshot/minute tables; append to minute_base + minute_patch and expose a merged
  view.
- Normalize event_time/ingest_time with strict window and watermark control.
- Low-latency engine for L1 hot path; unified batch/stream for L2/L3 corrections.

### DDB-07.04.02 Resources and isolation

- Dedicated compute and write paths for hot path; avoid contention with studies/backfills.
- Compute nodes for high concurrency; data nodes protect ingest and storage.
- HA for critical stream tables and resilient subscriptions.

### DDB-07.04.03 Monitoring and health snapshots

- Track p99 end-to-end latency, publish_delay, backlog, watermark lag.
- Data map shows latest health score and status; time series stay in monitoring.
- Quality and patch status must be traceable and auditable.

### DDB-07.04.04 POC acceptance gates

- Use the quantified thresholds per DDB-07.05 in
  [poc-planning-acceptance-metrics.md](./poc-planning-acceptance-metrics.md) for L1/L2/L3
  acceptance.
- Validate incremental enrichment, patch, and PIT replay consistency.