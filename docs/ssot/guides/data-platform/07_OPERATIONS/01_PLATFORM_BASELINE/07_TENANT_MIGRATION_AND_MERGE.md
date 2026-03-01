# Tenant Migration and Merge

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Platform
  Baseline](../01_PLATFORM_BASELINE.md)

> **Goal**: Allow tenant restructuring with minimal risk.

Key takeaways:

- Migrations are staged and reversible.
- Old namespaces remain read-only during transition.
- Backfills are pinned to known releases.

| Scenario      | Steps                                    | Risk Control     |
| ------------- | ---------------------------------------- | ---------------- |
| Split tenant  | clone namespace, remap queues            | dry-run in test  |
| Merge tenants | unify catalogs, re-tag tiers             | audit + approval |
| Move pipeline | update `resource.queue`, `catalog.owner` | staged deploy    |

Notes:

- Keep old namespace read-only during migration.
- Re-run backfill with pinned `release.version`.
