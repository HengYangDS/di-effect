---
Status: stable
Date: 2026-04-14
---

# Observability and Contracts: Caching

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## GOV-09.05 Data Service Caching and Nearline Compute

Goal: offload hot queries from realtime paths.

Cache layers:

- L1 hot cache: in-memory tables or local compute.
- L2 nearline cache: materialized views or pre-aggregates.
- L3 cold cache: parquet/object storage.

Cache strategy (example):

| Dataset      | cache.ttl_s      | cache.key | Invalidation     |
| ------------ | ---------------- | --------- | ---------------- |
| minute_rt    | CACHE_TTL_HOT_S  | date+sym  | periodic refresh |
| snapshot_rt  | CACHE_TTL_HOT_S  | sym       | write-triggered  |
| factor_daily | CACHE_TTL_COLD_S | date+sym  | batch refresh    |

Notes:

- Cache policy belongs in data product contracts.
- Resolve cache TTLs from contracts or metadata keys such as `cache.ttl_s`.
- Cache hit rate and SLA feed KPIs.