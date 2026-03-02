# PIT Backfill Acceptance Gates

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Quant Blueprint (Centralized,
  Non-Colo)](../16_QUANT_PLATFORM_BLUEPRINT.md)

> **Goal**: Define minimal pass/fail checks for PIT backfills.

Acceptance checks:

| Check             | Signal                 | Default threshold | Action on fail  |
| ----------------- | ---------------------- | ----------------- | --------------- |
| Volume parity     | `data.volume.rows`     | diff \<= 0.5%     | block publish   |
| Quality           | `quality.pass`         | true              | block publish   |
| PIT gaps          | `pit.gap.count`        | 0                 | freeze + replay |
| Freshness (if L1) | `hot.e2e_latency_ms`   | within tier       | degrade         |
| Lineage coverage  | `lineage.coverage_pct` | >= tier target    | block promotion |

Evidence bundle (minimum):

- backfill window + dataset id + `release.version`
- diff report (rows, key coverage)
- audit events (`audit.backfill_started`, `audit.backfill_completed`)
- lineage export snapshot

Notes:

- Thresholds follow `catalog.tier` defaults unless overridden.
- Any `pit.gap.count > 0` blocks promotion regardless of tier.
