# 16 Advanced Optimizations: Multi-Model Mapping

- **Last Updated**: 2026-02-20

______________________________________________________________________

## DDB-16.05 Multi-Model Capability Mapping

Goal: leverage multi-model engines for specialized workloads.

- Time series: market/minute/signal streams.
- Wide analytics: factors/fundamentals/risk aggregations.
- Key-value: metadata, feature registry, configuration tables.

Notes:

- Model choice follows access and update patterns.
- Complex queries should use materialized views or serving tables.
