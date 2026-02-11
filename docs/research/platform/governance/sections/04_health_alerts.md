# 04 Performance and Cost: Health Alerts

## 4.8 Data Map Health Score and Alert Routing

Score bands follow 3.1; this table focuses on routing actions.

| Status | Example trigger | Response |
| --- | --- | --- |
| green | all SLA met | routine check |
| yellow | P99 near threshold | confirm within P1 window (see 6.1) |
| red | SLA breach/quality fail | stabilize per runbook |

Alert event (JSON):

```json
{
  "event_type": "health_alert",
  "dataset_id": "ds://market/minute_rt",
  "score": 72,
  "status": "red",
  "signals": {"e2e_latency_ms_p99": 6200, "quality_pass": false},
  "runbook_id": "rbk_l1_hotpath_001",
  "owner": "data-platform",
  "ts": "2026-02-10T12:00:00Z"
}
```

Notes:

- Alert rules must align with runbook thresholds.
- `status` drives routing only; runbooks define actions.
- Thresholds align with SLA baselines in 6.7 and health score bands in 3.1.
- Response timelines follow the runbook template in 3.2.
