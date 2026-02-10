# 06 SLA and Supplier Management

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
  "freshness_sla_s": 5,
  "latency_p99_ms": 5000,
  "support_window": "trading_hours",
  "degradation_policy": "minute_only",
  "dependencies": ["ds://market/tick_rt"]
}
```

Note: SLA values align with the baselines in 6.7; override per dataset as needed.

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

## 6.3 Asset Sessions and Trading Hours Strategy

Example sessions:

| Asset | Session type | Example hours | trade_date mapping |
| --- | --- | --- | --- |
| Equity | day | 09:30-11:30, 13:00-15:00 | same day |
| Futures | day | 09:00-11:30, 13:30-15:00 | same day |
| Futures | night | 21:00-02:30 | next day |
| Options | day | 09:30-15:00 | same day |
| FX | 24x5 | Mon-Fri | session slices |

Principles:

- `trade_date` comes from `calendar`, not `event_time`.
- Night sessions need explicit mapping to avoid bar misalignment.
- Half-day and holidays must be in `calendar`.

## 6.4 External Vendor SLA and Failover Strategy

Vendor registry (example):

| vendor | datasets | ingest_mode | sla | backup | notes |
| --- | --- | --- | --- | --- | --- |
| vendor_a | tick/snapshot | leased line | P99 <= 2s | vendor_b | dual source |
| vendor_c | fundamentals | FTP | T+1 | local_cache | batch |
| vendor_d | news | API | <= 30m | local_cache | dedup |

Principles:

- L1 hot path requires dual-source or switchable backups.
- Map vendor SLA to internal runbooks.
- Vendor incidents logged in `vendor_incident_log`.

## 6.5 Change Impact Analysis Template

Change record fields:

| Field | Meaning |
| --- | --- |
| dataset_id | impacted dataset |
| change_type | schema/logic/backfill |
| compat | backward compatible? |
| downstream | impacted consumers |
| test_plan | regression plan |
| rollback | rollback path |

Checklist:

- Does it affect L1/L2/L3 SLA?
- Does it affect PIT consistency and replay semantics?
- Do API contracts or rate limits change?
- Has canary and dual-write validation completed?

Notes:

- Incompatible changes must bump `schema.version` major.
- Update data map and audit events after completion.

## 6.6 Data Map Required Fields (Short)

| Field | Required | Meaning | Example |
| --- | --- | --- | --- |
| dataset_id | yes | global identifier | ds://market/minute_rt |
| owner | yes | owner team | team:data |
| tier | yes | gold/silver/bronze | gold |
| schema.name | yes | schema name | minute_rt_v1 |
| schema.version | yes | version | 1.0.0 |
| partition | yes | partition strategy | date+sym |
| sla.freshness_s | yes | freshness | 5 |
| lineage.inputs | no | upstream deps | ds://market/tick_rt |
| lifecycle.retention_days | yes | retention | 180 |
| health.score | no | health score | 95 |

Notes:

- Missing required fields block publish.
- `health.*` fields are computed, not manually set.
- SLA values should align with the baselines in 6.7 unless explicitly overridden.

## 6.7 SLA Baselines (L1/L2/L3)

Default SLA baselines used across governance templates and examples:

| Tier | Delivery target | Latency target (P99) | Coverage | Notes |
| --- | --- | --- | --- | --- |
| L1 | <= 5s freshness | <= 5s end-to-end | >= 95% trading hours | gold hot path default |
| L2 | <= 15m availability | <= 15m end-to-end | trading hours | warm path default |
| L3 | <= 24h availability | <= 24h end-to-end | daily batch | cold path default |

Notes:

- Override per dataset via SLA contracts and data map fields.
- Changes to baselines must be audited and reflected in runbooks.
