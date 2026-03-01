# Layer 2 and 3 Metadata Templates

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Quant Blueprint (Centralized,
  Non-Colo)](../16_QUANT_PLATFORM_BLUEPRINT.md)

> **Goal**: Provide metadata defaults for intraday enrich (L2) and PIT finalize (L3).

L2 intraday enrich (pipeline):

```yaml
metadata:
  catalog.name: intraday_enrich
  catalog.owner: data-platform
  catalog.tier: silver
  dataset.id: ds://market/minute_enriched
  dataset.tier: silver
  governance.classification: internal
  ownership.team: data-platform
  quality.profile: standard
  obs.freshness_sla_s: 300
  backfill.event_window: PT2H
  release.version: 2026.1
```

L2 step (enrich write):

```yaml
metadata:
  source.type: dolphindb
  source.database: dfs://market_hot
  source.table: minute_base
  sink.type: dolphindb
  sink.database: dfs://market_hot
  sink.table: minute_enriched
  sink.mode: append
  resource.queue: warm_path
  sla.max_duration_s: 300
```

L3 PIT finalize (pipeline):

```yaml
metadata:
  catalog.name: minute_pit_finalize
  catalog.owner: data-platform
  catalog.tier: gold
  dataset.id: ds://market/minute_pit
  dataset.tier: gold
  governance.classification: internal
  ownership.team: platform
  quality.profile: governance
  backfill.window: 2026-02-01/2026-02-02
  lifecycle.retention_days: 365
  release.version: 2026.1
```

L3 step (finalize write):

```yaml
metadata:
  source.type: dolphindb
  source.database: dfs://market_hot
  source.table: minute_rt
  sink.type: dolphindb
  sink.database: dfs://market_hot
  sink.table: minute_pit
  sink.mode: append
  resource.queue: cold_path
  sla.max_duration_s: 1800
```

Notes:

- L2 schedules are typically 1-5 minutes; L3 is nightly.
- Use `backfill.event_window` for intraday, `backfill.window` for daily.
