# 4.2 Data Retention, Deletion, and Legal Hold (Minimal)

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**:
  [../02_OTHER_FOCUS_AREAS_GOVERNANCE_AND_COMPLIANCE.md](../02_OTHER_FOCUS_AREAS_GOVERNANCE_AND_COMPLIANCE.md)

> **Goal**: Ensure deletion is approved, auditable, and blocked by legal hold.

Lifecycle states (minimal):

| State         | Trigger            | Allowed actions | Evidence            |
| ------------- | ------------------ | --------------- | ------------------- |
| active        | normal production  | read/write      | catalog record      |
| archived      | retention reached  | read-only       | archive log         |
| legal_hold    | compliance request | read-only       | legal hold ticket   |
| purge_pending | approvals complete | read-only       | delete approval     |
| purged        | purge executed     | no access       | `purge_report.json` |

Deletion flow:

1. Submit delete request + approvals.
2. Check `governance.legal_hold` + downstream dependencies.
3. Execute purge and generate `purge_report.json`.
4. Update data map + emit audit event.

Notes:

- `lifecycle.retention_days` defines when archival begins.
- Legal hold overrides all purge requests.
