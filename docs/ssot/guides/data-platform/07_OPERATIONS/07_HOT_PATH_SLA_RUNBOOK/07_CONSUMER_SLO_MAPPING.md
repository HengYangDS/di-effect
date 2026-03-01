# Consumer SLO Mapping

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Hot Path SLA
  (5s)](../07_HOT_PATH_SLA_RUNBOOK.md)

> **Goal**: Tie consumer expectations to tiered alert thresholds.

Consumer to tier:

| Consumer            | Tier   | Primary signals                                     |
| ------------------- | ------ | --------------------------------------------------- |
| Live trading        | Gold   | `hot.e2e_latency_ms`, `hot.publish_error_rate`      |
| Risk                | Gold   | `hot.minute_publish_delay_ms`, `patch.backlog_rows` |
| Research (analysis) | Silver | `hot.e2e_latency_ms`, `stream.watermark_lag_ms`     |
| Mining              | Silver | `patch.backlog_rows`, `stream.backpressure_ratio`   |
| Reporting           | Bronze | `hot.publish_error_rate`, `patch.backlog_rows`      |

Tier thresholds (defaults):

| Tier   | P99 e2e latency      | Publish error rate | Patch backlog | Action         |
| ------ | -------------------- | ------------------ | ------------- | -------------- |
| Gold   | > 5s for 3 windows   | > 1% for 2 windows | > 100k rows   | page + degrade |
| Silver | > 15s for 5 windows  | > 2% for 3 windows | > 300k rows   | ticket + tune  |
| Bronze | > 60s for 10 windows | > 5% for 5 windows | > 1M rows     | notify         |

Notes:

- `catalog.tier` selects the default thresholds.
- Override per dataset when business impact is higher or lower.
