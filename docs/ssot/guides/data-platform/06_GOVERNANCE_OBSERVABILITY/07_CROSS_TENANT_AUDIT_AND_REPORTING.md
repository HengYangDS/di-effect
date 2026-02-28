# Cross-Tenant Audit and Reporting

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../06_GOVERNANCE_OBSERVABILITY.md](../06_GOVERNANCE_OBSERVABILITY.md)

> **Goal**: Provide governance reporting without exposing business logic.

Key takeaways:

- Audit data is sufficient for governance reporting.
- Sensitive logic remains hidden by design.
- Reports are role-scoped.

| Report        | Scope    | Fields                                                  |
| ------------- | -------- | ------------------------------------------------------- |
| Access report | tenant   | `principal`, `resource`, `decision`, `time`             |
| Change report | pipeline | `release.version`, `script.hash` (registry), `approver` |
| SLA report    | tenant   | `sla.max_duration_s`, `breach_count`                    |

Notes:

- Reports use audit logs only.
- No script content access required.

---
