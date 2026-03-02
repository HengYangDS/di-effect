# Dataset Scale Plan (200 -> 1000)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Quant Blueprint (Centralized,
  Non-Colo)](../16_QUANT_PLATFORM_BLUEPRINT.md)

> **Goal**: Expand dataset count with automation and guardrails.

Phased growth plan:

| Phase | Target      | Focus                                  | Automation                        | Guardrails                            |
| ----- | ----------- | -------------------------------------- | --------------------------------- | ------------------------------------- |
| 1     | 200 -> 400  | market + daily expansion               | schema auto-capture, catalog sync | required metadata + quality checks    |
| 2     | 400 -> 700  | alternative data (news/analyst/supply) | lineage auto-emit, classification | governance profile for sensitive data |
| 3     | 700 -> 1000 | derived features + internal data       | data product templates            | cost caps + tier gates                |

Onboarding template (minimum metadata):

- `catalog.name`, `catalog.owner`, `catalog.tier`
- `ownership.team`, `governance.classification`
- `schema.name`, `schema.version`
- `source.type`, `source.uri`
- `quality.profile`, `quality.checks`
- `obs.freshness_sla_s` (if streaming)
- `lifecycle.retention_days`, `lifecycle.archive_uri`
- `backfill.window` or `backfill.event_window`
- `lineage.emit`

Storage sizing heuristics (relative, validate with real volumes):

| Category             | Share of hot storage | Share of cold storage | Notes                      |
| -------------------- | -------------------- | --------------------- | -------------------------- |
| tick/quote/snapshot  | 50-70%               | 60-80%                | dominates raw volume       |
| minute bars          | 10-20%               | 10-15%                | core research base         |
| daily + fundamentals | 5-10%                | 5-10%                 | low volume, long retention |
| alternative data     | 5-15%                | 5-15%                 | bursty, variable schema    |
| metadata + lineage   | < 3%                 | < 3%                  | always retained            |

Notes:

- Use `catalog.tier` (gold/silver/bronze) to set SLO and retention by default.
- Storage shares are directional; actuals depend on coverage and column counts.
