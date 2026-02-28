# 4.4 Credential Lifecycle Management (Minimal)

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**:
  [../02_OTHER_FOCUS_AREAS_GOVERNANCE_AND_COMPLIANCE.md](../02_OTHER_FOCUS_AREAS_GOVERNANCE_AND_COMPLIANCE.md)

> **Goal**: Rotate credentials, enforce least privilege, and keep audit trails.

Key takeaways:

- Issue credentials through a central service, not manual sharing.
- Rotate every 90 days or on incident response.
- Record all changes in audit logs.

| Field           | Description           |
| --------------- | --------------------- |
| `credential_id` | unique id             |
| `subject`       | user/service identity |
| `issued_at`     | issue time (UTC)      |
| `expires_at`    | planned rotation      |
| `revoked_at`    | revoke time           |

Notes:

- Production credentials are never shared across teams.
- Bind credentials to `tenant_id` and `ownership.team`.
