# 05 Isolation and Ops: Metric Definitions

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
