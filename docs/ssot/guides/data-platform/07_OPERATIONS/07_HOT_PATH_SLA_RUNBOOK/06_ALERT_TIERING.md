# Alert Tiering

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Hot Path SLA
  (5s)](../07_HOT_PATH_SLA_RUNBOOK.md)

> **Goal**: Keep paging aligned to business impact.

| Severity | Trigger                                        | Action               | Owner          |
| -------- | ---------------------------------------------- | -------------------- | -------------- |
| P1       | `hot.e2e_latency_ms` p99 > 5000 for 3 windows  | page + degrade       | ops + platform |
| P1       | `hot.publish_error_rate` > 1% for 2 windows    | page + failover      | ops            |
| P2       | `stream.watermark_lag_ms` > 3000 for 5 windows | ticket + tune        | platform       |
| P2       | `patch.backlog_rows` > threshold               | ticket + batch patch | data eng       |
| P3       | `stream.backpressure_ratio` > 1.0 for 10 min   | notify + rebalance   | ops            |

Notes:

- Always include `release.version` and `ownership.team` in alert payloads.
- Suppress duplicates within a 10-15 min debounce window.
