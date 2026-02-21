# 07 Quality and Reliability: Backup and Restore

- **Last Updated**: 2026-02-20

______________________________________________________________________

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
- RPO/RTO targets align with GOV-06.07 in `docs/research/platform/governance/sections/06_sla_baselines.md`; drill cadence aligns with GOV-03.03 in `docs/research/platform/governance/sections/03_drill_checklist.md` and GOV-09.04 in `docs/research/platform/governance/sections/09_chaos_drills.md`.
