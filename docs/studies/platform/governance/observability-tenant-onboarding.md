---
Status: stable
Date: 2026-04-14
---

# ML and Research Governance: Tenant Onboarding

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## GOV-08.05 Tenant Onboarding and Access Provisioning

Process:

1. Register tenant: `tenant_id`, `cost_center`, `owner`.
1. Request datasets with use cases.
1. Approve roles and field-level policies.
1. Validate access with sample queries and SLA checks.
1. Log compliance events.

Required materials:

- `access_request.md` (purpose, scope, duration).
- `role_matrix.csv` (roles and fields).
- `approval_record.json` (approval chain).

Notes:

- Requests and approvals must be traceable.
- Access unused beyond the policy window is auto-revoked (per GOV-12.02 in
  [audit-accountability-access.md](audit-accountability-access.md)).