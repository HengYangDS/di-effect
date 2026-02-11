# 06 SLA and Supplier Management: SLA Contracts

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
