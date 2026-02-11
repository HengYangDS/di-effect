# 12 Ops Tooling: Resource Governance

## 12.8 Resource Governance

- L1 hot path uses fixed pools; isolate streaming and batch.
- Research queries use quotas and throttling.
- Storage cost is driven by tier + retention and requires approval for overages.
- Reserve `policy.capacity.headroom_pct` capacity for replay and backfill.
- Budget controls tie to `ownership.team`.
