---
Status: stable
Date: 2026-04-14
---

# SLA and Supplier Management: SLA Contracts

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## GOV-06.02 Data Product SLA Contract and API Rate Limits

SLA contract (JSON):

```json
{
  "dataset_id": "DATASET_ID",
  "tier": "DATASET_TIER",
  "availability_sla": "policy.sla.availability_pct",
  "freshness_sla_s": "policy.sla.l1.baseline_s",
  "latency_p99_ms": "policy.sla.l1.baseline_ms",
  "support_window": "SUPPORT_WINDOW",
  "degradation_policy": "DEGRADATION_POLICY",
  "dependencies": ["DEPENDENCY_DATASET_ID"]
}
```

Note: resolve `policy.sla.l1.baseline_*` to GOV-06.07 in
[sla-sla-baselines.md](sla-sla-baselines.md) baselines; set `policy.sla.availability_pct` per
contract and override per dataset under the relevant scope. Replace `DATASET_ID`, `DATASET_TIER`,
`SUPPORT_WINDOW`, `DEGRADATION_POLICY`, and `DEPENDENCY_DATASET_ID` per product contract.

API rate limits:

| Role/tenant   | sustained_qps                  | burst_qps                            | concurrency                            | Notes       |
| ------------- | ------------------------------ | ------------------------------------ | -------------------------------------- | ----------- |
| role:trading  | `policy.tier.l1.api.qps`       | `policy.tier.l1.api.burst_qps`       | `policy.tier.l1.api.concurrency`       | L1 priority |
| role:research | `policy.tier.l2.api.qps`       | `policy.tier.l2.api.burst_qps`       | `policy.tier.l2.api.concurrency`       | controlled  |
| role:external | `policy.tier.external.api.qps` | `policy.tier.external.api.burst_qps` | `policy.tier.external.api.concurrency` | hard limits |

Rate limit guidance:

- Use token/leaky buckets by `tenant_id` + `dataset_id`.
- Over-limit returns the rate-limit status code and records `rate_limit_event`.
- Gold datasets require isolation to avoid research contention.
- Resolve rate limit placeholders via tier rules GOV-11.06 in
  [cost-tier-rules.md](cost-tier-rules.md) and service policy.