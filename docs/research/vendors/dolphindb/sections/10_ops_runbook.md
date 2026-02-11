# 10 Ops Productization: Operations Runbook

## 10.7 Operations Runbook (High-Frequency Actions)

### 10.7.1 Daily health checks

- Subscription lag and backlog trend.
- Write stability and error rate.
- Critical view readability and consistency.

### 10.7.2 Subscription incident handling

- Identify upstream vs network issues.
- Rebuild subscriptions from last offset.
- Route late data into patch paths.

### 10.7.3 Backfill workflow

- Confirm window and data domain.
- Replay history and recompute.
- Reconcile and publish fixes.

### 10.7.4 L1 hot path degradation (short list)

| Trigger | Signal | Degrade action | Recovery |
| --- | --- | --- | --- |
| E2E P99 > SLO threshold (see 10.6) | `e2e_latency_ms` | drop heavy metrics, keep OHLCV | 3 windows stable |
| publish_delay > SLO threshold (see 10.6) | `publish_delay_ms` | raise watermark or shorten window | backlog cleared |
| patch backlog spike | `patch_backlog_rows` | bulk patch replay | backlog low |
| subscription errors | `sub_error_rate` | restart subscription or failover | subscription stable |
| write failures | `write_error_rate` | switch hot standby | writes stable |

Notes:

- Record degradation actions with start/end times.
- Trigger backfill and consistency checks after recovery.
- Use the governance runbook template (platform/governance 03_runbook_template) for full procedures.
- Align triggers with metrics in 5.3 and SLOs in 10.6.
