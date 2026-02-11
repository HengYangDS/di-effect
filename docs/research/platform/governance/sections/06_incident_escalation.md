# 06 SLA and Supplier Management: Incident Response

## 6.1 Alert Escalation and On-Call Coordination

Severity and response:

| Level | Example trigger | Ack SLA | Escalation | Notes |
| --- | --- | --- | --- | --- |
| P0 | L1 SLA breach + quality fail | <= 5 min | on-call -> platform -> business owner | immediate stabilization |
| P1 | SLA near threshold | <= 15 min | on-call -> platform | observe + mitigate |
| P2 | low priority | <= 60 min | on-call | scheduled fix |

Alert event (JSON):

```json
{
  "event_type": "incident_alert",
  "severity": "P0",
  "dataset_id": "ds://market/tick_rt",
  "signals": {"e2e_latency_ms_p99": 6800, "quality_pass": false},
  "ack_sla_min": 5,
  "escalation_chain": ["oncall:data", "oncall:platform", "owner:trading"],
  "ts": "2026-02-10T12:00:00Z"
}
```

Cross-team handoff checklist:

- Impact scope and business effect.
- Current status and stopgap actions.
- Required support and time windows.
- Next steps and owners.

Notes:

- Handoffs must be recorded in `incident_log`.
- Alert rules align with runbook thresholds.
