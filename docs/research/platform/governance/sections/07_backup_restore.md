# 07 Quality and Reliability: Backup and Restore

## 7.3 Backup/Snapshot/Restore Strategy

Goal: define RPO/RTO and drill frequency by tier.

| Tier | RPO | RTO | Snapshot frequency | Restore drills |
| --- | --- | --- | --- | --- |
| Gold | tier baseline | tier baseline | per runbook | monthly |
| Silver | tier baseline | tier baseline | per runbook | quarterly |
| Bronze | tier baseline | tier baseline | per runbook | semi-annual |

Notes:

- Backups include metadata, access policies, and job configs.
- Restore drills record `restore_run_id` and verification results.
- RPO/RTO targets align with 6.7; drill cadence aligns with 3.3 and 9.4.
