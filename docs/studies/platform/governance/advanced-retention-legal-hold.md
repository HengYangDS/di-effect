---
Status: stable
Date: 2026-04-14
---

# Cross-Region and Lifecycle: Retention and Legal Hold

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## GOV-10.04 Retention, Deletion, and Legal Hold

Lifecycle states:

| State         | Trigger           | Allowed actions | Notes            |
| ------------- | ----------------- | --------------- | ---------------- |
| active        | normal production | read/write      | default          |
| archived      | archive complete  | read-only       | cold storage     |
| legal_hold    | legal hold        | read-only       | deletion blocked |
| purge_pending | deletion approved | read-only       | waiting          |
| purged        | deletion done     | no access       | audit only       |

Deletion flow:

1. Submit deletion request and compliance approval.
1. Validate legal_hold and dependencies.
1. Execute deletion and generate `purge_report.json`.
1. Update data map and audit events.

Notes:

- Legal hold overrides all actions.
- Deletions run in low-traffic windows with rollback plans.