# 05 Isolation and Ops: Query Governance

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
- Table limits are examples; align to tier rules in 11.6 and SLA baselines in 6.7.
