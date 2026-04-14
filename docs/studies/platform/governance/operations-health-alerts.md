---
Status: stable
Date: 2026-04-14
---

# Performance and Cost: Health Alerts

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-03-27

## GOV-04.08 Data Map Health Score and Alert Routing

Score bands follow GOV-03.01 in [operations-health-score.md](./operations-health-score.md); this
table focuses on routing actions.

| Status | Example trigger         | Response                                                                                                             |
| ------ | ----------------------- | -------------------------------------------------------------------------------------------------------------------- |
| green  | all SLA met             | routine check                                                                                                        |
| yellow | P99 near threshold      | confirm within P1 window (per GOV-06.01 in [operations-incident-escalation.md](./operations-incident-escalation.md)) |
| red    | SLA breach/quality fail | stabilize per runbook                                                                                                |

Alert event (JSON):

```json
{
  "event_type": "health_alert",
  "dataset_id": "ds://market/minute_rt",
  "score": "health_score_value",
  "status": "red",
  "signals": {"e2e_latency_ms_p99": "latency_ms_p99_value", "quality_pass": false},
  "runbook_id": "rbk_l1_hotpath_001",
  "owner": "data-platform",
  "ts": "YYYY-MM-DDTHH:MM:SSZ"
}
```

Notes:

- Alert rules must align with runbook thresholds.
- `status` drives routing only; runbooks define actions.
- Thresholds align with SLA baselines per GOV-06.07 in
  [sla-sla-baselines.md](./sla-sla-baselines.md) and health score bands per GOV-03.01 in
  [operations-health-score.md](./operations-health-score.md).
- Response timelines follow the runbook template per GOV-03.02 in
  [operations-runbook-template.md](./operations-runbook-template.md).