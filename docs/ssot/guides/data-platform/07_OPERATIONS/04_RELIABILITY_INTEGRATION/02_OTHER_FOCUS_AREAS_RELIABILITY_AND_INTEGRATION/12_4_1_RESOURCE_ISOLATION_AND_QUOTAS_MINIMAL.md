# 4.1 Resource Isolation and Quotas (Minimal)

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**:
  [../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md](../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md)

> **Goal**: Protect L1 hot path from shared-resource contention.

Key takeaways:

- L1 workloads run in fixed resource pools and never share with batch jobs.
- Research queries use quotas and concurrency caps; throttling is automatic.
- Retention policy drives storage tiering and approval for overages.

Minimum rules:

- Keep 10-15% capacity headroom for backfill and incident recovery.
- Tag every pipeline with `ownership.team` and `catalog.tier`.
- Enforce `resource.queue` separation for L1/L2/L3 pools.
