# 05 Isolation and Ops: Flow Control

## 5.4 Flow Control and Backpressure Strategy

Goal: protect L1 hot path during peak load and avoid cascading jitter.

Key signals:

- `backlog_rows`, `queue_len`, `watermark_lag_ms`, `publish_delay_ms`, `sub_error_rate`.

Actions:

- Mild: adjust allowed delay and watermark for short disorder.
- Moderate: degrade to OHLCV or top-of-book, pause heavy metrics.
- Severe: route to patch, freeze publish, trigger replay.

State model:

| State | Trigger | Action | Exit |
| --- | --- | --- | --- |
| normal | backlog < threshold | publish normally | - |
| warning | backlog rising | watermark tuning | 3 windows stable |
| degrade | latency exceeds | degrade output | backlog falling |
| recover | backfill done | resume publish | quality gate pass |

Notes:

- Each degradation emits audit events with start/end times.
- Align with runbook thresholds in 3.2 and SLA baselines in 6.7.
