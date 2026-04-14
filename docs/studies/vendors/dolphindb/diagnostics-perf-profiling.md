---
Status: stable
Date: 2026-04-14
---

# Advanced Optimizations: Performance and Profiling

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## DDB-16.01 Performance Limits (Specialized)

Goal: push ingest and query throughput to hardware limits while keeping stability.

Key strategies:

- Partition pruning first: queries must hit partition keys.
- Sorting and compression: set `sortKey` and compression for hot tables.
- Batch writes: avoid frequent tiny writes that amplify IO.
- Compute separation: compute nodes focus on queries/streams; data nodes on storage.
- Memory/disk tiering: keep hot data on memory/fast disk, archive cold data.

Notes:

- Optimization must follow access patterns and measured hotspots.
- Always pair with performance checks and regression baselines.

---

## DDB-16.08 End-to-End Performance Profiling Template

Goal: identify L1 bottlenecks and close the optimization loop.

Steps:

1. Decompose: ingest to normalize to aggregate to publish.
1. Capture P95/P99 and throughput per stage.
1. Map against SLA budget to find bottlenecks.

Example metric table (align with DDB-14.01 in
[`scale-sla-budget-gates.md`](scale-sla-budget-gates.md)):

| Stage     | Metric          | Target                                                                                                                                                                                                                                |
| --------- | --------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| ingest    | `ingest_lag_ms` | budget share `policy.sla.l1.budget.ingest_pct` of L1 baseline (per DDB-14.01 in [`scale-sla-budget-gates.md`](scale-sla-budget-gates.md), DDB-07.05 in [`poc-planning-acceptance-metrics.md`](poc-planning-acceptance-metrics.md))    |
| normalize | `normalize_ms`  | budget share `policy.sla.l1.budget.normalize_pct` of L1 baseline (per DDB-14.01 in [`scale-sla-budget-gates.md`](scale-sla-budget-gates.md), DDB-07.05 in [`poc-planning-acceptance-metrics.md`](poc-planning-acceptance-metrics.md)) |
| aggregate | `write_ms`      | budget share `policy.sla.l1.budget.aggregate_pct` of L1 baseline (per DDB-14.01 in [`scale-sla-budget-gates.md`](scale-sla-budget-gates.md), DDB-07.05 in [`poc-planning-acceptance-metrics.md`](poc-planning-acceptance-metrics.md)) |
| publish   | `publish_ms`    | budget share `policy.sla.l1.budget.publish_pct` of L1 baseline (per DDB-14.01 in [`scale-sla-budget-gates.md`](scale-sla-budget-gates.md), DDB-07.05 in [`poc-planning-acceptance-metrics.md`](poc-planning-acceptance-metrics.md))   |

Notes:

- Use the L1 baseline per DDB-07.05 in
  [`poc-planning-acceptance-metrics.md`](poc-planning-acceptance-metrics.md) and the policy
  budget shares to compute absolute values.
- Optimize only the bottleneck stage, not the whole chain.
- Always re-run regression and keep rollback ready.