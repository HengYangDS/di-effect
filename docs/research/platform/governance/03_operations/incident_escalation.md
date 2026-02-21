# 06 SLA and Supplier Management: Incident Response

- **Last Updated**: 2026-02-20

______________________________________________________________________

## GOV-06.01 Alert Escalation and On-Call Coordination

Severity and response:

| Level | Example trigger              | Ack SLA                | Escalation                            | Notes                   |
| ----- | ---------------------------- | ---------------------- | ------------------------------------- | ----------------------- |
| P0    | L1 SLA breach + quality fail | SSOT incident template | on-call to platform to business owner | immediate stabilization |
| P1    | SLA near threshold           | SSOT incident template | on-call to platform                   | observe + mitigate      |
| P2    | low priority                 | SSOT incident template | on-call                               | scheduled fix           |

Alert event (JSON):

```json
{
  "event_type": "incident_alert",
  "severity": "P0",
  "dataset_id": "ds://market/tick_rt",
  "signals": {"e2e_latency_ms_p99": "latency_ms_p99_value", "quality_pass": false},
  "ack_sla_min": "ack_sla_min",
  "escalation_chain": ["oncall:data", "oncall:platform", "owner:trading"],
  "ts": "YYYY-MM-DDTHH:MM:SSZ"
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
- SSOT incident template and response windows: `docs/ssot/guides/data-platform/07_OPERATIONS/06_INCIDENT_TEMPLATE.md`.
