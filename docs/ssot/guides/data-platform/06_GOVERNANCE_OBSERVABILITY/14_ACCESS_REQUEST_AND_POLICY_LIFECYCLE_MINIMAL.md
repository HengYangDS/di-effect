# Access Request and Policy Lifecycle (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Governance and
  Observability](../06_GOVERNANCE_OBSERVABILITY.md)

> **Goal**: Make permission changes explicit and auditable.

Lifecycle (minimum):

1. Request access with `tenant_id`, `role`, and `dataset_id`.
1. Approve and emit a policy version.
1. Enforce in view/API layer with allow/mask rules.
1. Review periodically and revoke when expired.

Audit events (minimum):

| Event              | Required fields                                     |
| ------------------ | --------------------------------------------------- |
| `access.requested` | `tenant_id`, `role`, `dataset_id`, `principal`      |
| `access.granted`   | `tenant_id`, `role`, `dataset_id`, `policy_version` |
| `access.revoked`   | `tenant_id`, `role`, `dataset_id`, `policy_version` |

Notes:

- Avoid writing field-level policies into raw tables.
- Use the same audit sink as other governance events.
