# 10 Ops Productization: Operations Runbook

## 10.7 Operations Runbook (High-Frequency Actions)

### Daily health checks

- Subscription lag and backlog trend.
- Write stability and error rate.
- Critical view readability and consistency.

### Subscription incident handling

- Identify upstream vs network issues.
- Rebuild subscriptions from last offset.
- Route late data into patch paths.

### Backfill workflow

- Confirm window and data domain.
- Replay history and recompute.
- Reconcile and publish fixes.

### L1 hot path degradation (short list)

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
