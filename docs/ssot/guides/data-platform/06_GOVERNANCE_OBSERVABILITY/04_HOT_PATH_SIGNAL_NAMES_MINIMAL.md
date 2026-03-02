# Hot Path Signal Names - Minimal

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Governance and
  Observability](../06_GOVERNANCE_OBSERVABILITY.md)

> **Goal**: Keep hot path signals aligned with the SLA runbook.

Key takeaways:

- Use the same signal names across dashboards and audits.
- Thresholds are driven by the hot path runbook.

| Signal                        | Meaning                      | Notes                    |
| ----------------------------- | ---------------------------- | ------------------------ |
| `hot.e2e_latency_ms`          | end-to-end latency (p95/p99) | event_time -> publish    |
| `hot.minute_publish_delay_ms` | minute publish delay         | minute_end -> publish    |
| `patch.backlog_rows`          | patch backlog size           | align to tier thresholds |
| `stream.watermark_lag_ms`     | stream watermark lag         | short-term buffer        |
| `quality.pass`                | quality gate result          | false blocks publish     |
| `pit.gap.count`               | PIT gap count                | must be 0                |

Notes:

- Signals are emitted, not metadata keys.
- Keep thresholds consistent with
  [Data Platform - Operations Runbook - Hot Path SLA
  (5s)](../07_OPERATIONS/07_HOT_PATH_SLA_RUNBOOK.md).
