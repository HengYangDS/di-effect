---
Status: stable
Date: 2026-04-14
---

# Isolation and Ops: Flow Control

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-03-27

## GOV-05.04 Flow Control and Backpressure Strategy

Goal: protect L1 hot path during peak load and avoid cascading jitter.

Key signals:

- `backlog_rows`, `queue_len`, `watermark_lag_ms`, `publish_delay_ms`, `sub_error_rate`.

Actions:

- Mild: adjust allowed delay and watermark for short disorder.
- Moderate: degrade to OHLCV or top-of-book, pause heavy metrics.
- Severe: route to patch, freeze publish, trigger replay.

State model:

| State   | Trigger                 | Action           | Exit              |
| ------- | ----------------------- | ---------------- | ----------------- |
| normal  | backlog below threshold | publish normally | -                 |
| warning | backlog rising          | watermark tuning | 3 windows stable  |
| degrade | latency exceeds         | degrade output   | backlog falling   |
| recover | backfill done           | resume publish   | quality gate pass |

Notes:

- Each degradation emits audit events with start/end times.
- Align with runbook thresholds per GOV-03.02 in
  [operations-runbook-template.md](./operations-runbook-template.md) and SLA baselines per GOV-06.07
  in [sla-sla-baselines.md](./sla-sla-baselines.md).
