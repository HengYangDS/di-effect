# 09 Observability and Contracts: Anomaly Response

## 9.7 Anomaly Detection and Self-Healing

Goal: reduce MTTR through automation.

Signals:

- `e2e_latency_ms_p99`, `backlog_rows`, `write_error_rate`.
- `quality_pass`, `pit_gap_count`, `sub_error_rate`.

Self-healing actions (example):

| Trigger | Action | Guard |
| --- | --- | --- |
| backlog spike | pause publish + patch | audit event |
| subscription drop | auto reconnect | max retries 3 |
| write failures | switch node | alert within 5 min |

Notes:

- All actions generate `incident_log` events.
- Failed self-healing escalates to on-call.
