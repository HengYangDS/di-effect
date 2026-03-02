# Impact Analysis and Change Blast Radius

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Governance and
  Observability](../06_GOVERNANCE_OBSERVABILITY.md)

> **Goal**: Make change risk explicit and block unsafe promotions.

Key takeaways:

- Impact is derived from metadata diffs and lineage graph, not code.
- Changes are classified as low/medium/high with explicit gates.
- Blast radius is based on downstream count, tier, and SLA scope.

| Change type                 | Detection                             | Impact | Gate                        | Notes                    |
| --------------------------- | ------------------------------------- | ------ | --------------------------- | ------------------------ |
| Schema compatibility change | `schema.compatibility` != `backward`  | High   | approval + migration plan   | requires replay/backfill |
| Schema version major bump   | `schema.version` major increment      | High   | approval + replay window    | update consumers         |
| Lineage edge change         | `inputs/outputs` diff                 | High   | lineage diff + validation   | update data map          |
| Quality profile downgrade   | `quality.profile` relax               | Medium | governance approval         | document risk            |
| Retention reduction         | `lifecycle.retention_days` decrease   | High   | governance + legal approval | data loss risk           |
| Resource reduction          | `resource.*` decrease > 20%           | Medium | capacity test               | performance risk         |
| Owner/team change           | `catalog.owner`/`ownership.team` diff | Medium | owner approval              | audit accountability     |
| New sink type               | `sink.type` change                    | High   | integration test + replay   | new system boundary      |

Blast radius scoring (example):

```text
impact_score = downstream_count * tier_weight + sla_criticality
tier_weight: bronze=1, silver=3, gold=5
sla_criticality: 0 (none), 3 (non-critical), 6 (critical)
```

Gates by score:

- `impact_score` < 10: owner approval + standard CI.
- `impact_score` 10-24: platform approval + replay window.
- `impact_score` >= 25: platform + governance approval, canary + rollback plan.

Required artifacts for high impact:

- lineage diff report (`inputs/outputs` changes)
- consumer impact list (downstream datasets)
- replay plan + validation window
- updated data map snapshot

Notes:

- Impact analysis does not require script content access.
- Store impact reports in the audit sink for traceability.
