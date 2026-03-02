# Serving Strategy and Consumer SLAs

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Quant Blueprint (Centralized,
  Non-Colo)](../16_QUANT_PLATFORM_BLUEPRINT.md)

> **Goal**: Align serving surfaces with consumer needs and SLA tiers.

Consumer lanes:

| Consumer            | Primary surface             | Data class                | SLA              | Notes                      |
| ------------------- | --------------------------- | ------------------------- | ---------------- | -------------------------- |
| Research (analysis) | DolphinDB query + memmap    | minute/daily/fundamentals | T+0/T+1          | batch-first, PIT required  |
| Mining              | DolphinDB + feature exports | minute/intraday           | 5 min to 1 hr    | model-ready data, patch OK |
| Strategy research   | memmap + snapshots          | daily/minute              | minutes to hours | reproducible snapshots     |
| Live trading        | hot API + cache             | tick/snapshot/minute      | \<= 5s           | minimal fields, strict SLA |
| Risk                | API + curated tables        | minute/daily              | \<= 5s intraday  | stable schemas             |
| Reporting           | BI/exports                  | daily/fundamentals        | T+1              | immutable outputs          |
| Data service        | unified API                 | tier-based                | 5s/5min/T+1      | multi-tenant gate          |

Tiered SLO defaults (override per dataset):

| Tier   | Hot path freshness | Minute v0 publish p99 | L2 enrich SLA | L3 finalize | Availability | Lineage coverage |
| ------ | ------------------ | --------------------- | ------------- | ----------- | ------------ | ---------------- |
| Gold   | \<= 5s             | \<= 5s                | \<= 5 min     | T+0 03:00   | 99.9%        | >= 0.95          |
| Silver | \<= 15s            | \<= 15s               | \<= 30 min    | T+1 08:00   | 99.5%        | >= 0.90          |
| Bronze | \<= 60s            | \<= 60s               | \<= 2 hrs     | T+2 12:00   | 99.0%        | >= 0.80          |

Notes:

- Set `catalog.tier` and `obs.freshness_sla_s` to bind SLOs.
- Use `sla.max_duration_s` and `quality.profile` to enforce run-time limits.
- Hot path targets apply to tick/snapshot/minute; batch targets apply to daily/fundamental.

Serving rules:

- Hot path reads from `minute_rt` (base + latest patch) for L1 consumers.
- L2/L3 consumers read curated PIT views for correctness.
- Exports (memmap/files) are versioned and tied to `release.version`.
- All serving surfaces enforce `tenant_id`, `dataset_id`, and policy metadata.
