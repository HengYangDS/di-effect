# 01 Data Products and Examples: Batch Products

## 1.5 Batch Data Product Examples

| dataset_id | tier | update_cycle | freshness_sla_s | retention | partition | notes |
| --- | --- | --- | --- | --- | --- | --- |
| ds://fundamental/finance_quarterly | Silver | quarterly | l3_baseline_s | hot 5y + archive | report_date+sym | strict PIT |
| ds://fundamental/valuation_daily | Silver | daily | l3_baseline_s | hot 3y + archive | trade_date+sym | unified valuation |
| ds://news/sentiment_daily | Silver | daily | l3_baseline_s | hot 2y + archive | trade_date+sym | NLP version fixed |
| ds://supplychain/relationship | Bronze | monthly | l3_baseline_s | hot 5y + archive | snapshot_date | graph semantics labeled |
| ds://analyst/report_daily | Silver | daily | l3_baseline_s | hot 2y + archive | trade_date+sym | dedup + copyright |

Notes:

- `update_cycle` is business cadence, not arrival frequency.
- Batch data must supply `as_of_time` and `version_tag` for replay.
- Resolve `l3_baseline_s` to 6.7 baselines and override per dataset contract when cadence exceeds the default.
