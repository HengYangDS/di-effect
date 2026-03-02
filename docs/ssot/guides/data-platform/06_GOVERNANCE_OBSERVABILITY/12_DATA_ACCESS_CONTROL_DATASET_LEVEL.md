# Data Access Control - Dataset-Level

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Governance and
  Observability](../06_GOVERNANCE_OBSERVABILITY.md)

> **Goal**: Restrict dataset access by environment, tier, and classification.

Key takeaways:

- `governance.classification`, `governance.region`, and `catalog.tier` drive access.
- Dev access is scoped and read-only by default.
- Unknown `governance.classification` denies by default.

| Rule           | Condition                                | Decision                             | Notes                   |
| -------------- | ---------------------------------------- | ------------------------------------ | ----------------------- |
| Tier gate      | `catalog.tier=gold` and `env=prod`       | only `role:platform`                 | Protect critical assets |
| PII gate       | `governance.classification=pii`          | `role:platform` or `role:governance` | Require approval        |
| Residency gate | `governance.region=cn-hk` and `env=prod` | only `role:platform`                 | Keep data in-region     |
| Dev access     | `env=dev`                                | allow `role:developer`               | Read-only by default    |
| Analyst access | `catalog.owner=self`                     | allow `role:analyst`                 | Own datasets only       |

Notes:

- Use `governance.classification`, `governance.region`, and `catalog.tier`.
- Enforce at IO manager and registry; deny by default when unknown.
