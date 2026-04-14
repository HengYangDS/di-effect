---
Status: stable
Date: 2026-04-14
---

# SLA and Supplier Management: Data Map Fields

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## GOV-06.06 Data Map Required Fields (Short)

| Field                    | Required | Meaning            | Example                  |
| ------------------------ | -------- | ------------------ | ------------------------ |
| dataset_id               | yes      | global identifier  | ds://market/minute_rt    |
| owner                    | yes      | owner team         | team:data                |
| tier                     | yes      | gold/silver/bronze | gold                     |
| schema.name              | yes      | schema name        | minute_rt_v1             |
| schema.version           | yes      | version            | SCHEMA_VERSION           |
| partition                | yes      | partition strategy | date+sym                 |
| sla.freshness_s          | yes      | freshness          | policy.sla.l1.baseline_s |
| lineage.inputs           | no       | upstream deps      | ds://market/tick_rt      |
| lifecycle.retention_days | yes      | retention          | RETENTION_DAYS           |
| health.score             | no       | health score       | computed                 |

Notes:

- Missing required fields block publish.
- `health.*` fields are computed, not manually set.
- SLA values should align with the baselines per GOV-06.07 in
  [sla-sla-baselines.md](sla-sla-baselines.md) unless explicitly overridden.
- Resolve `SCHEMA_VERSION` from the schema registry and `RETENTION_DAYS` from contracts or SSOT
  retention baselines.