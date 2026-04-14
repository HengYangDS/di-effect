---
Status: stable
Date: 2026-04-14
---

# Quality and Reliability: Backup and Restore

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## GOV-07.03 Backup/Snapshot/Restore Strategy

Goal: define RPO/RTO and drill frequency by tier.

| Tier   | RPO           | RTO           | Snapshot frequency | Restore drills |
| ------ | ------------- | ------------- | ------------------ | -------------- |
| Gold   | tier baseline | tier baseline | per runbook        | monthly        |
| Silver | tier baseline | tier baseline | per runbook        | quarterly      |
| Bronze | tier baseline | tier baseline | per runbook        | semi-annual    |

Notes:

- Backups include metadata, access policies, and job configs.
- Restore drills record `restore_run_id` and verification results.
- RPO/RTO targets align with GOV-06.07 in [`sla-sla-baselines.md`](sla-sla-baselines.md); drill
  cadence aligns with GOV-03.03 in
  [`operations-drill-checklist.md`](operations-drill-checklist.md) and GOV-09.04 in
  [`observability-chaos-drills.md`](observability-chaos-drills.md).