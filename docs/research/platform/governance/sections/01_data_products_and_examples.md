# 01 Data Products and Examples

## 1.1 L1 Hot Path Data Products (tick/snapshot/minute)

| dataset_id | tier | freshness_sla_s | publish_sla_s | retention | partition | notes |
| --- | --- | --- | --- | --- | --- | --- |
| ds://market/tick_rt | Gold | 5 | 5 | hot 30d + archive | date+sym | e2e P99 per 6.7 baseline |
| ds://market/snapshot_rt | Gold | 5 | 5 | hot 30d + archive | date+sym | depth can be trimmed |
| ds://market/minute_rt | Gold | 5 | 5 | hot 180d + archive | date+sym | patch window 10-30m |

Notes:

- `publish_sla_s` measures event_time -> external availability.
- Historical data beyond hot storage goes to object storage with PIT traceability.
- SLA values align with the baselines in 6.7.

## 1.2 End-to-End Example (tick -> minute -> factor -> memmap)

- Ingest: market feeds into `st_tick_raw` with `event_time/ingest_time`, dedup and watermark control.
- Normalize: write to `tick_norm` with standardized IDs and `valid_from/valid_to`.
- Aggregate: time-series engine builds `minute_base`, records `watermark_lag_s`.
- Patch: `minute_patch` for late ticks with `patch_backlog_rows` thresholds.
- Quality: row/null/uniqueness checks; `quality.pass=false` blocks publish.
- Publish: subscriptions/API; update data map health snapshot.
- Export: `minute_base` to parquet/arrow or `numpy.memmap` for research.

Notes:

- `memmap` exports indexed by `schema.name/version` to avoid drift.
- PIT consistency checks required after patch completion.

## 1.3 Data Map Entity Example (JSON)

```json
{
  "dataset_id": "ds://market/minute_rt",
  "name": "minute_rt",
  "tier": "gold",
  "owner": "data-platform",
  "source": ["mdl", "ftp"],
  "schema": {"name": "minute_rt_v1", "version": "1.0.0"},
  "partition": {"type": "date+sym"},
  "sla": {"freshness_s": 5, "publish_s": 5},
  "lifecycle": {"retention_days": 30, "archive_uri": "oss://cold/market/minute"},
  "lineage": {"inputs": ["ds://market/tick_rt"], "outputs": ["ds://factor/alpha_base"]},
  "health": {"score": 95, "status": "green", "e2e_latency_ms_p99": 3800}
}
```

Notes:

- `health` is a data map extension, not a policy metadata key.
- `lineage.inputs/outputs` enable replay and audit.
- SLA fields align with the baselines in 6.7.

## 1.4 Consumer Scenario Mapping

| Consumer | Tier | Access | Latency target | Notes |
| --- | --- | --- | --- | --- |
| Research/analysis | Silver | batch/API | T+1/T+0 | supports as-of and replay |
| Strategy research | Gold/Silver | API/subscription | L1/L2 baseline (see 6.7) | tiered supply |
| Live trading | Gold | subscription/API | L1 baseline (see 6.7) | read-only view |
| Risk | Gold | API | L1 baseline (see 6.7) | shared with trading |
| Reporting | Silver | batch | T+1 | consistent semantics |
| Data services | Gold/Silver | API | L1/L2 baseline (see 6.7) | SLA-controlled |

Notes:

- Multi-tier consumption requires explicit tier and SLA.
- Reporting defaults to T+1 to avoid contention with L1.

## 1.5 Batch Data Product Examples

| dataset_id | tier | update_cycle | freshness_sla_s | retention | partition | notes |
| --- | --- | --- | --- | --- | --- | --- |
| ds://fundamental/finance_quarterly | Silver | quarterly | 86400 | hot 5y + archive | report_date+sym | strict PIT |
| ds://fundamental/valuation_daily | Silver | daily | 43200 | hot 3y + archive | trade_date+sym | unified valuation |
| ds://news/sentiment_daily | Silver | daily | 43200 | hot 2y + archive | trade_date+sym | NLP version fixed |
| ds://supplychain/relationship | Bronze | monthly | 259200 | hot 5y + archive | snapshot_date | graph semantics labeled |
| ds://analyst/report_daily | Silver | daily | 43200 | hot 2y + archive | trade_date+sym | dedup + copyright |

Notes:

- `update_cycle` is business cadence, not arrival frequency.
- Batch data must supply `as_of_time` and `version_tag` for replay.

## 1.6 PIT As-of Semantics and Reconciliation

Principles:

- `event_time` is business time; `ingest_time` is ingestion time.
- PIT uses `as_of_time` with `valid_from/valid_to` as the anchor.

Example query:

```sql
select *
from fundamental.finance_quarterly
where sym = "600000"
  and valid_from <= as_of_time
  and (valid_to > as_of_time or isNull(valid_to));
```

Reconciliation guidance:

- Align key row counts and checksums.
- Fix `as_of_time` windows after close (e.g., 20:00).
