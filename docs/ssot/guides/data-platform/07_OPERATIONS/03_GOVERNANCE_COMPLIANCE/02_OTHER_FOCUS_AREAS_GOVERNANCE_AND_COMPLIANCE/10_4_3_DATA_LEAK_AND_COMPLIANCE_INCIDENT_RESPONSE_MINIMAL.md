# 4.3 Data Leak and Compliance Incident Response (Minimal)

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**:
  [../02_OTHER_FOCUS_AREAS_GOVERNANCE_AND_COMPLIANCE.md](../02_OTHER_FOCUS_AREAS_GOVERNANCE_AND_COMPLIANCE.md)

> **Goal**: Contain data leaks and preserve audit evidence.

| Stage     | Action                             | Evidence              |
| --------- | ---------------------------------- | --------------------- |
| Detect    | DLP/audit alert                    | incident ticket       |
| Contain   | revoke tokens + quarantine exports | `access.revoke` event |
| Notify    | compliance + stakeholders          | comms log             |
| Remediate | rotate secrets + patch             | change record         |

Notes:

- Link incidents to `export_event` and `audit_event` ids.
- Use the incident template for postmortem and follow-ups.
