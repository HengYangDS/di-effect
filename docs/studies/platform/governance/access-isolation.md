---
Status: stable
Date: 2026-04-14
---

# Isolation and Ops: Access and Enforcement

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## GOV-05.01 Multi-Tenant Isolation and Field-Level Enforcement

Execution flow:

1. Submit access request with `tenant_id`, `role`, `dataset_id`.
1. Approval generates a policy version with audit logs.
1. Enforce field filters and masking at view/API layers.
1. Periodic review and access revocation with compliance reports.

Isolation levels:

| Level       | Method               | Use case                  |
| ----------- | -------------------- | ------------------------- |
| Physical    | dedicated cluster/db | highly sensitive data     |
| Logical     | tenant_id + views    | shared multi-tenant       |
| Row-level   | row filters          | multi-business lines      |
| Field-level | mask/allow lists     | external or low-privilege |

Audit event (JSON):

```json
{
  "event_type": "access_grant",
  "tenant_id": "tenant_alpha",
  "role": "role:research",
  "dataset_id": "ds://fundamental/finance_quarterly",
  "policy_version": "policy_version_id",
  "approved_by": "owner:governance",
  "ts": "YYYY-MM-DDTHH:MM:SSZ"
}
```

Notes:

- Access changes must emit `access_grant/access_revoke` events.
- Enforce masking in service layers, not raw tables.