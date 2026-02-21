# 13 Delivery Readiness: Alignment with di-effect

- **Last Updated**: 2026-02-20

______________________________________________________________________

## DDB-13.07 Alignment with di-effect (Recommended)

| Focus             | DolphinDB implementation             | di-effect alignment                           |
| ----------------- | ------------------------------------ | --------------------------------------------- |
| Dataset identity  | db/table/view                        | `dataset.id`, `schema.name`, `schema.version` |
| L1 SLA            | stream tables + engines + watermarks | `obs.freshness_sla_s`, `resource.queue`       |
| Late correction   | minute_patch                         | `backfill.late_policy=patch`                  |
| PIT history       | zipper + valid_from/valid_to         | `pit.gap.count`, `valid_from/valid_to`        |
| Quality gate      | custom checks                        | `quality.profile`, `quality.pass`             |
| Lineage           | input/output tables                  | `lineage.emit`, `inputs/outputs`              |
| Access governance | roles + ACL                          | `governance.classification`, `ownership.team` |
| Data map          | catalog + health                     | `catalog.*` + health extensions               |

Notes:

- Health fields belong to data map extensions, not policy metadata keys.
- Configure critical fields per dataset, not as global hardcoded defaults.
