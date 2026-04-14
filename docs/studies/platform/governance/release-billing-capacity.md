---
Status: stable
Date: 2026-04-14
---

# Performance and Cost: Billing and Capacity

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## GOV-04.06 Multi-Tenant Billing and Capacity Forecasting

Billing fields:

- `tenant_id`, `cost_center`, `workload_type`, `dataset.tier`.

Allocation formulas:

- `compute_cost = cpu_core_hours * price_cpu + mem_gb_hours * price_mem`.
- `storage_cost = hot_gb_month * price_hot + cold_gb_month * price_cold`.
- `network_cost = egress_gb * price_egress`.

Capacity estimation:

- `daily_ingest_gb = rows_per_day * avg_row_bytes / 1e9`.
- `storage_gb = daily_ingest_gb * retention_days * replica_factor / compression_ratio`.
- `peak_write_mb_s = peak_rows_s * avg_row_bytes / 1e6`.

Notes:

- L1 hot path billed independently to avoid research contention.
- Forecasts include a policy-defined headroom buffer (`policy.capacity.headroom_pct`).