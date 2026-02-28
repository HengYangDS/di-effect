# 8.6 Backup, Snapshot, and Restore (Minimal)

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**:
  [../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md](../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md)

> **Goal**: Align RPO/RTO targets with dataset tier.

Tier matrix (minimum):

| Tier   | RPO       | RTO        | Snapshot cadence | Restore drill |
| ------ | --------- | ---------- | ---------------- | ------------- |
| Gold   | \<= 5 min | \<= 60s    | every 15 min     | monthly       |
| Silver | \<= 1 h   | \<= 30 min | daily            | quarterly     |
| Bronze | \<= 24 h  | \<= 4 h    | weekly           | semiannual    |

Notes:

- Backups include metadata, access policies, and job configs.
- Restore drills must record `restore_run_id` and verification results.
