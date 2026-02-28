# Data Map Access Control Matrix

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../06_GOVERNANCE_OBSERVABILITY.md](../06_GOVERNANCE_OBSERVABILITY.md)

> **Goal**: Define who can see what in the data map UI.

Key takeaways:

- Visibility is role-scoped and dataset-centric.
- Script content is never exposed through the data map.
- PII is redacted consistently by governance policy.

| Role    | Visible fields                                      | Actions                   | Redaction policy                  |
| ------- | --------------------------------------------------- | ------------------------- | --------------------------------- |
| Viewer  | `catalog.*`, `schema.*`, lineage edges              | search, view              | PII redacted, no script hashes    |
| Owner   | viewer + `quality.pass`, `obs.*`, `release.version` | annotate, request refresh | PII redacted, script hash visible |
| Auditor | viewer + `ownership.*`, approvals, impact reports   | export report             | PII redacted, no script content   |

Notes:

- Access is gated by `catalog.tier` and `governance.classification`.
- All data map access is logged and auditable.

---
