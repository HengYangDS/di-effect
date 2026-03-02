# Data Retention, Deletion, and Legal Hold (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Governance and
  Compliance](../02_OTHER_FOCUS_AREAS_GOVERNANCE_AND_COMPLIANCE.md)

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
1. Check `governance.legal_hold` + downstream dependencies.
1. Execute purge and generate `purge_report.json`.
1. Update data map + emit audit event.

Notes:

- `lifecycle.retention_days` defines when archival begins.
- Legal hold overrides all purge requests.
