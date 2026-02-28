# Multi-Tenant Isolation - Minimal

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../06_GOVERNANCE_OBSERVABILITY.md](../06_GOVERNANCE_OBSERVABILITY.md)

> **Goal**: Provide safe defaults for multi-team environments.

Key takeaways:

- Namespaces and tiers are the primary fences.
- Secrets are scoped by tenant.
- Cross-tenant access is deny-by-default.

| Dimension | Mechanism                    | Policy                   |
| --------- | ---------------------------- | ------------------------ |
| Namespace | `resource.queue` / namespace | isolate per team         |
| Data tier | `catalog.tier`               | access gating            |
| Env       | `env`                        | dev/test/prod separation |
| Secrets   | vault path                   | per-namespace            |

Notes:

- Use `resource.queue` and `catalog.tier` as primary fences.
- Deny cross-namespace access by default.

---
