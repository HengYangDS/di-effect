# Signals and Dashboards

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Hot Path SLA
  (5s)](../07_HOT_PATH_SLA_RUNBOOK.md)

> **Goal**: Monitor the hot path with a minimal, actionable signal set.

Latency and freshness:

- `hot.e2e_latency_ms` (p95, p99)
- `hot.minute_publish_delay_ms`
- `stream.watermark_lag_ms`
- `stream.ingest_lag_ms`

Throughput and backpressure:

- `hot.events_per_s`
- `stream.backpressure_ratio`
- `ddb.write_rows_s`

Reliability:

- `hot.publish_error_rate`
- `patch.backlog_rows`
- `patch.max_version_gap`

Dashboards:

- Hot path SLA (latency + freshness).
- Patch backlog and late-event rate.
- DolphinDB write health (latency, failures).
- Consumer lag (Kafka/Redis offsets).
