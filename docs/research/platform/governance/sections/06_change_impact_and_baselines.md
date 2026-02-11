# 06 SLA and Supplier Management: Change Impact and Baselines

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
| sla.freshness_s | yes | freshness | l1_baseline_s |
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
- Template placeholders `l1_baseline_*`, `l2_baseline_*`, `l3_baseline_*` resolve to this table (convert units as needed).
- Changes to baselines must be audited and reflected in runbooks.
