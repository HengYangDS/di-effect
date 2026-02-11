# 07 Quality and Reliability: Backup and Restore

## 7.3 Backup/Snapshot/Restore Strategy

Goal: define RPO/RTO and drill frequency by tier.

| Tier | RPO | RTO | Snapshot frequency | Restore drills |
| --- | --- | --- | --- | --- |
| Gold | <= 5 min | <= 60s | every 15 min | monthly |
| Silver | <= 1 h | <= 30 min | daily | quarterly |
| Bronze | <= 24 h | <= 4 h | weekly | semi-annual |

Notes:

- Backups include metadata, access policies, and job configs.
- Restore drills record `restore_run_id` and verification results.
