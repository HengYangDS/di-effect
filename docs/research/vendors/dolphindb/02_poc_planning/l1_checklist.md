# 07 Core Templates: POC L1 Checklist

- **Last Updated**: 2026-02-20

______________________________________________________________________

## DDB-07.04 L1 SLA Implementation Checklist (Centralized, non-colo)

### DDB-07.04.01 Data path and table strategy

- Separate tick/snapshot/minute tables; append to minute_base + minute_patch and expose a merged view.
- Normalize event_time/ingest_time with strict window and watermark control.
- Low-latency engine for L1 hot path; unified batch/stream for L2/L3 corrections.

### DDB-07.04.02 Resources and isolation

- Dedicated compute and write paths for hot path; avoid contention with research/backfills.
- Compute nodes for high concurrency; data nodes protect ingest and storage.
- HA for critical stream tables and resilient subscriptions.

### DDB-07.04.03 Monitoring and health snapshots

- Track p99 end-to-end latency, publish_delay, backlog, watermark lag.
- Data map shows latest health score and status; time series stay in monitoring.
- Quality and patch status must be traceable and auditable.

### DDB-07.04.04 POC acceptance gates

- Use the quantified thresholds per DDB-07.05 in `docs/research/vendors/dolphindb/sections/07_poc_acceptance_metrics.md` for L1/L2/L3 acceptance.
- Validate incremental enrichment, patch, and PIT replay consistency.
