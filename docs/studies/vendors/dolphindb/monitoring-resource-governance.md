---
Status: stable
Date: 2026-04-14
---

# Ops Tooling: Resource Governance

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## DDB-12.08 Resource Governance

- L1 hot path uses fixed pools; isolate streaming and batch.
- Research queries use quotas and throttling.
- Storage cost is driven by tier + retention and requires approval for overages.
- Reserve `policy.capacity.headroom_pct` capacity for replay and backfill.
- Budget controls tie to `ownership.team`.