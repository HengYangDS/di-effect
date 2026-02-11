# 08 ML and Research Governance: Tenant Onboarding

## 8.5 Tenant Onboarding and Access Provisioning

Process:

1. Register tenant: `tenant_id`, `cost_center`, `owner`.
2. Request datasets with use cases.
3. Approve roles and field-level policies.
4. Validate access with sample queries and SLA checks.
5. Log compliance events.

Required materials:

- `access_request.md` (purpose, scope, duration).
- `role_matrix.csv` (roles and fields).
- `approval_record.json` (approval chain).

Notes:

- Requests and approvals must be traceable.
- Access unused for 90 days is auto-revoked.
