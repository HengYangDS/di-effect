# 10 Ops Productization: Data Productization and Service Layer

## 10.4 Data Productization and Service Layer

- Separate feature tables from serving tables.
- Downstream access reads serving views or materialized tables.
- Data products carry quality and SLA metrics.

### 10.4.1 L1/L2/L3 release flow

- L1 (Hot): publish v0 minute_base + patch; low latency first, health and SLA snapshots visible.
- L2 (Warm): enrich within governance baselines (see platform governance 6.7); patch version labeled, quality/lineage complete.
- L3 (Cold/PIT): archive within L3 baseline window (see platform governance 6.7) with PIT consistency and replay evidence.
