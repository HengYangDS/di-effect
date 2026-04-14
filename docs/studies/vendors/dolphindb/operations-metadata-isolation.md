---
Status: stable
Date: 2026-04-14
---

# Ops Productization: Metadata and Isolation

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## DDB-10.01 Naming and Metadata Standards

### DDB-10.01.01 Dataset naming

- `{domain}_{zone}_{granularity}`: `md_raw_tick`, `md_clean_bar`, `factor_feature_daily`.
- Consistent domain prefixes: `md`, `trade`, `risk`, `nav`.

### DDB-10.01.02 Field naming

- Time fields: `ts` (event time) + `date` (partition).
- Symbol fields: `sym`.
- Account fields: `account`.

### DDB-10.01.03 Metadata registration

- owner, schema_version, refresh_sla, quality_level.
- All changes recorded in metadata and audit logs.

### DDB-10.01.04 Minimal metadata for onboarding

- `dataset.id`, `catalog.owner`, `catalog.tier`.
- `schema.name`, `schema.version`.
- `governance.classification`, `ownership.team`.
- `obs.freshness_sla_s` (L1/L2).
- `lifecycle.retention_days`, `lifecycle.archive_uri`.
- `lineage.emit` and `inputs/outputs` (traceability).

---

## DDB-10.02 Multi-Tenant and Resource Isolation

- Separate research and production compute pools.
- Isolate batch jobs from streaming to protect P99.
- Control high-risk queries via queues or throttling.
- Logical isolation: `tenant_id` + row-level filters + masked views.
- Physical isolation for critical tenants (dedicated DB/table).
- Hybrid strategy: Gold uses physical isolation; Silver/Bronze logical.

Notes:

- Permissions and masking triggered by `governance.classification`.
- `ownership.team` binds operational responsibility.