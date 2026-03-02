# Data Map Quality Checks - Minimal

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Governance and
  Observability](../06_GOVERNANCE_OBSERVABILITY.md)

> **Goal**: Keep the data map accurate with lightweight, policy-aligned checks.

Key takeaways:

- Checks are dataset-centric and do not require script access.
- Gold tier gates are strict; lower tiers can warn.

| Check             | Signal                  | Threshold      | Action        |
| ----------------- | ----------------------- | -------------- | ------------- |
| Coverage          | `lineage.coverage_pct`  | >= 0.99 (gold) | block prod    |
| Gap count         | `lineage.gap.count`     | == 0           | replay/resync |
| Lineage freshness | `lineage.refresh.lag_s` | \<= SLA        | resync job    |
| Catalog freshness | `catalog.refresh.lag_s` | \<= SLA        | resync job    |
| Index freshness   | `data.map.index.lag_s`  | \<= SLA        | rebuild index |
| Ownership         | `catalog.owner.missing` | == 0           | block prod    |

Notes:

- Signal names are metrics/events, not metadata keys.
- Use the same thresholds as the data map SLOs in the runbook.
