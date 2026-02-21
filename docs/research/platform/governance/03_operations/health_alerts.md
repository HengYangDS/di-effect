# 04 Performance and Cost: Health Alerts

- **Last Updated**: 2026-02-20

______________________________________________________________________

## GOV-04.08 Data Map Health Score and Alert Routing

Score bands follow GOV-03.01 in `docs/research/platform/governance/sections/03_health_score.md`; this table focuses on routing actions.

| Status | Example trigger         | Response                                                                                                           |
| ------ | ----------------------- | ------------------------------------------------------------------------------------------------------------------ |
| green  | all SLA met             | routine check                                                                                                      |
| yellow | P99 near threshold      | confirm within P1 window (per GOV-06.01 in `docs/research/platform/governance/sections/06_incident_escalation.md`) |
| red    | SLA breach/quality fail | stabilize per runbook                                                                                              |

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
- Thresholds align with SLA baselines per GOV-06.07 in `docs/research/platform/governance/sections/06_sla_baselines.md` and health score bands per GOV-03.01 in `docs/research/platform/governance/sections/03_health_score.md`.
- Response timelines follow the runbook template per GOV-03.02 in `docs/research/platform/governance/sections/03_runbook_template.md`.
