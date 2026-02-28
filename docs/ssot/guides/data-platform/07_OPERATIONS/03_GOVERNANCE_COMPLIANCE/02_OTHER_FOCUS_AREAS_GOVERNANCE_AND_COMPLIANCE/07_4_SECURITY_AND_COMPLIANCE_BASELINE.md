# 4. Security and Compliance Baseline

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**:
  [../02_OTHER_FOCUS_AREAS_GOVERNANCE_AND_COMPLIANCE.md](../02_OTHER_FOCUS_AREAS_GOVERNANCE_AND_COMPLIANCE.md)

> **Goal**: Provide minimum viable security posture.

| Control   | Mechanism                               | Evidence          |
| --------- | --------------------------------------- | ----------------- |
| Secrets   | vault + rotation                        | audit log entries |
| PII       | `governance.classification` + redaction | redaction reports |
| Access    | RBAC/ABAC                               | access reports    |
| Retention | `lifecycle.*`                           | archive logs      |

Notes:

- Never log raw PII; enforce `governance.redact_keys`.
- Audit logs are append-only.

Security baseline (minimal):

| Area    | Requirement          | Evidence           |
| ------- | -------------------- | ------------------ |
| Secrets | rotate every 90 days | rotation audit log |
| PII     | classify + redact    | redaction report   |
| Access  | least privilege      | access review      |
| Audit   | retain >= 365 days   | retention policy   |

Policy hooks:

- Block deployment if `governance.classification` is missing.
- Warn if `audit.sink` not configured in prod.
- Redaction required for `pii` or `confidential` tiers.
