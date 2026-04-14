---
Status: stable
Date: 2026-04-14
---

# SLA and Supplier Management: SLA Baselines

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## GOV-06.07 SLA Baselines (L1/L2/L3)

Default SLA baselines used across governance templates and examples:

| Tier | Delivery target                                | Latency target (P99)                         | Coverage                                                       | Notes                 |
| ---- | ---------------------------------------------- | -------------------------------------------- | -------------------------------------------------------------- | --------------------- |
| L1   | freshness target `policy.sla.l1.baseline_s`    | end-to-end target `policy.sla.l1.baseline_s` | coverage target `policy.sla.availability_pct` of trading hours | gold hot path default |
| L2   | availability target `policy.sla.l2.baseline_s` | end-to-end target `policy.sla.l2.baseline_s` | coverage target `policy.sla.availability_pct` of trading hours | warm path default     |
| L3   | availability target `policy.sla.l3.baseline_s` | end-to-end target `policy.sla.l3.baseline_s` | coverage target `policy.sla.availability_pct` of batch windows | cold path default     |

Notes:

- Override per dataset via SLA contracts and data map fields.
- Resolve placeholders (`policy.sla.l1.baseline_s`, `policy.sla.l1.baseline_ms`,
  `policy.sla.l2.baseline_s`, `policy.sla.l3.baseline_s`) via the policy registry.
- Default values and enforcement live in SSOT
  ([`hot-path-sla-5s.md`](../../../guides/data-platform/operations/hot-path-sla-5s.md),
  [`appendix.md`](../../../guides/data-platform/appendix.md)).
- Changes to baselines must be audited and reflected in runbooks.