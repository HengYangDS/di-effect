# 01 Data Products and Examples: Batch Products

## 1.5 Batch Data Product Examples

| dataset_id | tier | update_cycle | freshness_sla_s | retention | partition | notes |
| --- | --- | --- | --- | --- | --- | --- |
| ds://fundamental/finance_quarterly | Silver | quarterly | policy.sla.l3.baseline_s | `lifecycle.retention_days` + archive | report_date+sym | strict PIT |
| ds://fundamental/valuation_daily | Silver | daily | policy.sla.l3.baseline_s | `lifecycle.retention_days` + archive | trade_date+sym | unified valuation |
| ds://news/sentiment_daily | Silver | daily | policy.sla.l3.baseline_s | `lifecycle.retention_days` + archive | trade_date+sym | NLP version fixed |
| ds://supplychain/relationship | Bronze | monthly | policy.sla.l3.baseline_s | `lifecycle.retention_days` + archive | snapshot_date | graph semantics labeled |
| ds://analyst/report_daily | Silver | daily | policy.sla.l3.baseline_s | `lifecycle.retention_days` + archive | trade_date+sym | dedup + copyright |

Notes:

- `update_cycle` is business cadence, not arrival frequency.
- Batch data must supply `as_of_time` and `version_tag` for replay.
- Resolve `policy.sla.l3.baseline_s` to 6.7 baselines and override per dataset contract when cadence exceeds the default.
- Retention baselines follow SSOT in `../../../../ssot/guides/data-platform/16_QUANT_PLATFORM_BLUEPRINT.md`.
