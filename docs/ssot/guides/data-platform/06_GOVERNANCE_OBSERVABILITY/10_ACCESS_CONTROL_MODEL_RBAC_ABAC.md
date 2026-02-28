# Access Control Model - RBAC + ABAC

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../06_GOVERNANCE_OBSERVABILITY.md](../06_GOVERNANCE_OBSERVABILITY.md)

> **Goal**: Enforce least-privilege for scripts, pipelines, data, and secrets.

Key takeaways:

- RBAC defines roles; ABAC defines conditions.
- Enforcement happens at registry, pipeline, and runtime.
- Break-glass access is explicit and audited.

Policy fields:

- `principal` (examples: `user:alice`, `role:analyst`)
- `action` (examples: `read`, `write`, `execute`, `approve`)
- `resource` (examples: `script:*`, `pipeline:orders_etl`)
- `condition` (examples: `env=prod`, `catalog.owner=self`, `governance.region=cn-hk`)

Minimum policies:

| Resource   | Analyst        | Developer  | Platform           |
| ---------- | -------------- | ---------- | ------------------ |
| `script`   | read/write own | none       | read/write/approve |
| `pipeline` | read           | read/write | read/write         |
| `dataset`  | read own       | none       | read/write         |
| `secret`   | none           | none       | manage             |

Enforcement points:

- Script registry (authoring/read/approval/promotion)
- Pipeline registry (publish/update/deploy)
- Runtime (step execution/data access/secret fetch)
- Observability (log redaction/masked views)

Notes:

- ABAC conditions should include `env`, `catalog.owner`, `catalog.tier`,
  `governance.classification`, and `governance.region`.
- Break-glass access is logged with approval metadata.

---
