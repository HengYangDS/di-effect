---
Status: stable
Date: 2026-04-14
---

# Scale and SLA: Cost and Ops Governance

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


## DDB-14.04 Data Cost Optimization and Hot/Cold Tiering

- Tier by access frequency and SLA.
- Keep high-value features hot; move historical raw data cold.
- Use aggregation and downsampling to reduce storage cost.
- **Last Updated**: 2026-02-20

---

## DDB-14.07 Error Budget and SLA Governance

- Track monthly SLA compliance and error budget burn.
- Trigger throttling or degradation when budgets are exceeded.
- Use error budgets to prioritize performance work.

---

## DDB-14.08 Automated Operations and Governance

- Auto health checks and alerts for critical jobs.
- Standardized patch/backfill workflows.
- Unified metrics and cost on governance dashboards.