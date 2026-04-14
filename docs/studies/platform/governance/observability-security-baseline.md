---
Status: stable
Date: 2026-04-14
---

# Observability and Contracts: Security Baseline

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-03-27

## GOV-09.06 Security Baseline and Audit Automation

Security baseline:

- SSO + MFA enforced.
- least privilege with role tiers.
- TLS and encrypted storage.
- key rotation and cert expiry alerts.

Audit automation:

- Daily export of `access_grant/access_revoke` summaries.
- High-privilege changes require secondary approval.
- External exports must log `export_event`.

Checklist:

| Check                   | Cadence | Action          |
| ----------------------- | ------- | --------------- |
| privileged role changes | daily   | approval review |
| stale permissions       | weekly  | auto revoke     |
| external exports        | daily   | audit archive   |

Notes:

- Security baseline maps to `governance.classification`.
- Audit scripts integrate with orchestration and gates.
- Export logging follows GOV-07.05 in
  [compliance-export-compliance.md](./compliance-export-compliance.md); audit reports follow
  GOV-05.08 in [access-audit-report.md](./access-audit-report.md).