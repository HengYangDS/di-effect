# 16 Advanced Optimizations: Performance and Profiling

## 16.1 Performance Limits (Specialized)

Goal: push ingest and query throughput to hardware limits while keeping stability.

Key strategies:

- Partition pruning first: queries must hit partition keys.
- Sorting and compression: set `sortKey` and compression for hot tables.
- Batch writes: avoid frequent tiny writes that amplify IO.
- Compute separation: compute nodes focus on queries/streams; data nodes on storage.
- Memory/disk tiering: keep hot data on memory/fast disk, archive cold data.

Notes:

- Optimization must follow access patterns and measured hotspots.
- Always pair with benchmarks and regression baselines.

## 16.8 End-to-End Performance Profiling Template

Goal: identify L1 bottlenecks and close the optimization loop.

Steps:

1. Decompose: ingest -> normalize -> aggregate -> publish.
2. Capture P95/P99 and throughput per stage.
3. Map against SLA budget to find bottlenecks.

Example metric table (align with 14.1):

| Stage | Metric | Target |
| --- | --- | --- |
| ingest | `ingest_lag_ms` | <= 30% of L1 baseline (see 14.1, 7.5) |
| normalize | `normalize_ms` | <= 15% of L1 baseline (see 14.1, 7.5) |
| aggregate | `write_ms` | <= 40% of L1 baseline (see 14.1, 7.5) |
| publish | `publish_ms` | <= 15% of L1 baseline (see 14.1, 7.5) |

Notes:

- Use the L1 baseline in 7.5 to compute absolute values.
- Optimize only the bottleneck stage, not the whole chain.
- Always re-run regression and keep rollback ready.
