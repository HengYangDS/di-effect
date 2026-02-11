# 05 Isolation and Ops: Metric and Query Governance

## 5.5 Semantic Metric Definitions and Versioning

Goal: unify metric semantics across research/risk/trading.

Metric template:

| Field | Meaning | Example |
| --- | --- | --- |
| metric_id | metric identifier | `mkt.vwap_1m` |
| expr | expression | `sum(price*size)/sum(size)` |
| window | window | `1m` |
| grain | grain | `sym+minute` |
| unit | unit | `price` |
| owner | owner | `team:alpha` |
| version | version | `1.2.0` |
| inputs | datasets | `ds://market/tick_rt` |

Example (JSON):

```json
{
  "metric_id": "mkt.vwap_1m",
  "expr": "sum(price*size)/sum(size)",
  "window": "1m",
  "grain": "sym+minute",
  "unit": "price",
  "owner": "team:alpha",
  "version": "1.2.0",
  "inputs": ["ds://market/tick_rt"]
}
```

Notes:

- Metric changes require gate approvals and version bumps.
- Map metrics to serving tables or materialized views.

## 5.6 Query Governance and Resource Limits

Goal: protect clusters from low-quality queries and preserve L1.

Rules:

- Interactive queries include partition keys (`date`/`sym`).
- Enforce `limit` and `timeout_s` by default.
- Block cross-table full joins and unfiltered scans.

Quota example:

| Role | Concurrency | Max scan | Timeout | Notes |
| --- | --- | --- | --- | --- |
| role:trading | 20 | 2 GB | 5s | low latency |
| role:research | 10 | 20 GB | 60s | controlled |
| role:external | 5 | 1 GB | 10s | hard limits |

Notes:

- Register templated queries in `query_catalog`.
- Over-limit queries degrade or queue to protect hot paths.
