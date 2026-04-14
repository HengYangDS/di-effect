---
Status: stable
Date: 2026-04-14
---

# Isolation and Ops: Metric Definitions

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-03-27

## GOV-05.05 Semantic Metric Definitions and Versioning

Goal: unify metric semantics across studies/risk/trading.

Metric template:

| Field     | Meaning           | Example                        |
| --------- | ----------------- | ------------------------------ |
| metric_id | metric identifier | `mkt.vwap_1m`                  |
| expr      | expression        | `sum(price*size)/sum(size)`    |
| window    | window            | `policy.metric.window.default` |
| grain     | grain             | `sym+minute`                   |
| unit      | unit              | `price`                        |
| owner     | owner             | `team:alpha`                   |
| version   | version           | `1.2.0`                        |
| inputs    | datasets          | `ds://market/tick_rt`          |

Example (JSON):

```json
{
  "metric_id": "mkt.vwap_1m",
  "expr": "sum(price*size)/sum(size)",
  "window": "policy.metric.window.default",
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
- Resolve `policy.metric.window.default` via the observability window policy per GOV-09.01 in
  [observability-sla-metrics.md](./observability-sla-metrics.md).