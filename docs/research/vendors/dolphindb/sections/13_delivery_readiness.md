# 13 Delivery Readiness

## 13.1 Common Troubleshooting Checklist

- Subscription lag rising: check backlog and network health.
- Query jitter: verify partition pruning and resource contention.
- Write failures: check permissions and disk capacity.

## 13.2 Production Go-Live Checklist (Short)

- Confirm version and compatibility level.
- Enable HA for critical stream tables.
- Validate subscription recovery and replay paths.
- SLA dashboards and alerts ready (aligned to 7.5 and governance 6.7).
- Rollback path and incident plan complete.

## 13.3 Rollback and Incident Playbook (Template)

- Stop new subscriptions and writes.
- Switch to legacy platform or prior tables.
- Replay to fill gaps after recovery.

## 13.4 Data Catalog and Lineage Template

- Catalog includes owner, schema_version, refresh_sla.
- Lineage records input datasets, key scripts, and outputs.

## 13.5 Security and Compliance (Extended)

- Tiered access control for sensitive data.
- Encryption and audit for critical datasets.
- SSO integrated with audit logs.

## 13.6 End-to-End Path (Overview)

- tick -> bar -> factor -> signal -> serving.
- Subscription and replay consistency checks.
- Continuous quality and SLA monitoring.

## 13.7 Alignment with di-effect (Recommended)

| Focus | DolphinDB implementation | di-effect alignment |
| --- | --- | --- |
| Dataset identity | db/table/view | `dataset.id`, `schema.name`, `schema.version` |
| L1 SLA | stream tables + engines + watermarks | `obs.freshness_sla_s`, `resource.queue` |
| Late correction | minute_patch | `backfill.late_policy=patch` |
| PIT history | zipper + valid_from/valid_to | `pit.gap.count`, `valid_from/valid_to` |
| Quality gate | custom checks | `quality.profile`, `quality.pass` |
| Lineage | input/output tables | `lineage.emit`, `inputs/outputs` |
| Access governance | roles + ACL | `governance.classification`, `ownership.team` |
| Data map | catalog + health | `catalog.*` + health extensions |

Notes:

- Health fields belong to data map extensions, not policy metadata keys.
- Configure critical fields per dataset, not as global hardcoded defaults.

## 13.8 Research -> SSOT Promotion Checklist

- Produce a POC evidence pack (see 9.1) and meet SLA/consistency gates (L1 per 7.5; L2/L3 per governance 6.7).
- Freeze schema and partition strategy with `schema.name/version`.
- Complete lineage and data map fields for traceability and search.
- Provide runbooks and degradation paths.
- Promote validated conclusions into SSOT with evidence links.
