# 05 Isolation and Ops: Delivery Package

- **Last Updated**: 2026-02-20

______________________________________________________________________

## GOV-05.07 Delivery Package and Self-Service Consumption

Package contents:

- Dataset contract (`dataset_contract.json`).
- Sample queries and usage guide (`README.md`).
- Evidence artifacts per GOV-04.07 in `docs/research/platform/governance/sections/04_release_acceptance.md` (`sla_metrics.csv`, `quality_report.json`, `lineage_snapshot.json`, `audit_report.json`, `ops_drill.md`).
- Access request and permission guide (`access_guide.md`).

Checklist:

| Item        | Required | Notes                                                                                                   |
| ----------- | -------- | ------------------------------------------------------------------------------------------------------- |
| contract    | yes      | aligned with `schema.version`                                                                           |
| samples     | yes      | 3-5 typical queries                                                                                     |
| sla/quality | yes      | recent trading window per GOV-06.07 in `docs/research/platform/governance/sections/06_sla_baselines.md` |
| lineage     | yes      | complete inputs/outputs                                                                                 |
| audit/drill | optional | for gold and regulated data                                                                             |
| runbook     | optional | recommended for Gold                                                                                    |

Notes:

- Self-service requires rate limits and quota parameters.
- Package versions track dataset versions.
