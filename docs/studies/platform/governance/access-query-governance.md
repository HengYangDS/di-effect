---
Status: stable
Date: 2026-04-14
---

# Isolation and Ops: Query Governance

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## GOV-05.06 Query Governance and Resource Limits

Goal: protect clusters from low-quality queries and preserve L1.

Rules:

- Interactive queries include partition keys (`date`/`sym`).
- Enforce `limit` and `timeout_s` by default.
- Block cross-table full joins and unfiltered scans.

Quota template:

Resolve via tier rules GOV-11.06 in [`cost-tier-rules.md`](cost-tier-rules.md) and SLO budgets
GOV-06.07 in [`sla-sla-baselines.md`](sla-sla-baselines.md).

| Role          | Concurrency                              | Max scan                             | Timeout                                | Notes       |
| ------------- | ---------------------------------------- | ------------------------------------ | -------------------------------------- | ----------- |
| role:trading  | `policy.tier.l1.query.concurrency`       | `policy.tier.l1.query.scan_gb`       | `policy.tier.l1.query.timeout_s`       | low latency |
| role:research | `policy.tier.l2.query.concurrency`       | `policy.tier.l2.query.scan_gb`       | `policy.tier.l2.query.timeout_s`       | controlled  |
| role:external | `policy.tier.external.query.concurrency` | `policy.tier.external.query.scan_gb` | `policy.tier.external.query.timeout_s` | hard limits |

Notes:

- Register templated queries in `query_catalog`.
- Over-limit queries degrade or queue to protect hot paths.
- Table values are placeholders; align to tier rules per GOV-11.06 in
  [`cost-tier-rules.md`](cost-tier-rules.md) and SLA baselines per GOV-06.07 in
  [`sla-sla-baselines.md`](sla-sla-baselines.md).