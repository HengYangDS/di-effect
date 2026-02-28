# 4.5 Break-Glass Access (Minimal)

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**:
  [../02_OTHER_FOCUS_AREAS_GOVERNANCE_AND_COMPLIANCE.md](../02_OTHER_FOCUS_AREAS_GOVERNANCE_AND_COMPLIANCE.md)

> **Goal**: Allow emergency access without losing auditability.

| Step    | Action                        | Evidence               |
| ------- | ----------------------------- | ---------------------- |
| Request | open incident + justification | `incident_id`          |
| Grant   | time-boxed minimal role       | `access.granted` event |
| Revoke  | auto-revoke at expiry         | `access.revoked` event |
| Review  | postmortem + follow-up        | review record          |

Notes:

- Full-access grants must trigger immediate alerts.
- Always attach `incident_id` to audit events.
