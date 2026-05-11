---
Status: stable
Date: 2026-04-14
---

# Isolation and Ops: Delivery Package

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## GOV-05.07 Delivery Package and Self-Service Consumption

Package contents:

- Dataset contract (`dataset_contract.json`).
- Sample queries and usage guide ([release-readme.md](release-readme.md)).
- Evidence artifacts per GOV-04.07 in [release-release-acceptance.md](release-release-acceptance.md)
  (`sla_metrics.csv`, `quality_report.json`, `lineage_snapshot.json`, `audit_report.json`,
  `ops_drill.md`).
- Access request and permission guide ([access-readme.md](access-readme.md)).

Checklist:

| Item        | Required | Notes                                                                               |
| ----------- | -------- | ----------------------------------------------------------------------------------- |
| contract    | yes      | aligned with `schema.version`                                                       |
| samples     | yes      | 3-5 typical queries                                                                 |
| sla/quality | yes      | recent trading window per GOV-06.07 in [sla-sla-baselines.md](sla-sla-baselines.md) |
| lineage     | yes      | complete inputs/outputs                                                             |
| audit/drill | optional | for gold and regulated data                                                         |
| runbook     | optional | recommended for Gold                                                                |

Notes:

- Self-service requires rate limits and quota parameters.
- Package versions track dataset versions.