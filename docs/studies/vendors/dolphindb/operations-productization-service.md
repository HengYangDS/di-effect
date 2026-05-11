---
Status: stable
Date: 2026-04-14
---

# Ops Productization: Data Productization and Service Layer

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## DDB-10.04 Data Productization and Service Layer

- Separate feature tables from serving tables.
- Downstream access reads serving views or materialized tables.
- Data products carry quality and SLA metrics.

### DDB-10.04.01 L1/L2/L3 release flow

- L1 (Hot): publish v0 minute_base + patch; low latency first, health and SLA snapshots visible.
- L2 (Warm): enrich within governance baselines (per GOV-06.07 in
  [`../../platform/governance/sla-sla-baselines.md`][ref-1]); patch version labeled, quality/lineage
  complete.
- L3 (Cold/PIT): archive within L3 baseline window (per GOV-06.07 in
  [`../../platform/governance/sla-sla-baselines.md`][ref-2]) with PIT consistency and replay
  evidence.

[ref-1]: ../../platform/governance/sla-sla-baselines.md
[ref-2]: ../../platform/governance/sla-sla-baselines.md
