# 06 SLA and Supplier Management: Incident Response and Contracts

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

## 6.2 Data Product SLA Contract and API Rate Limits

SLA contract (JSON):

```json
{
  "dataset_id": "ds://market/minute_rt",
  "tier": "gold",
  "availability_sla": "99.9%",
  "freshness_sla_s": "l1_baseline_s",
  "latency_p99_ms": "l1_baseline_ms",
  "support_window": "trading_hours",
  "degradation_policy": "minute_only",
  "dependencies": ["ds://market/tick_rt"]
}
```

Note: resolve `l1_baseline_*` to 6.7 baselines; override per dataset as needed.

API rate limits:

| Role/tenant | sustained_qps | burst_qps | concurrency | Notes |
| --- | --- | --- | --- | --- |
| role:trading | 200 | 400 | 50 | L1 priority |
| role:research | 50 | 100 | 20 | controlled |
| role:external | 20 | 40 | 10 | hard limits |

Rate limit guidance:

- Use token/leaky buckets by `tenant_id` + `dataset_id`.
- Over-limit returns 429 and records `rate_limit_event`.
- Gold datasets require isolation to avoid research contention.
