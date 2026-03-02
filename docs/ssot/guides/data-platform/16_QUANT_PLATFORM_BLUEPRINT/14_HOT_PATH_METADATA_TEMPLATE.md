# Hot Path Metadata Template

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Quant Blueprint (Centralized,
  Non-Colo)](../16_QUANT_PLATFORM_BLUEPRINT.md)

> **Goal**: Provide a minimal, policy-aligned metadata starter for L1.

Pipeline metadata (example):

```yaml
metadata:
  trigger.type: event
  trigger.source: kafka
  trigger.event: topic://market_ticks
  obs.freshness_sla_s: 5
  catalog.name: market_hot_path
  catalog.owner: data-platform
  catalog.tier: gold
  dataset.id: ds://market/minute_rt
  dataset.tier: gold
  governance.classification: internal
  ownership.team: platform
  release.version: 2026.1
```

Step metadata (ingest):

```yaml
metadata:
  source.type: kafka
  source.params:
    bootstrap_servers: kafka:9092
    topics: [market_ticks]
    max_messages: 10000
    timeout_s: 1.0
    value.format: json
  checkpoint.store.type: redis
  checkpoint.store.uri: redis://redis:6379/0
  checkpoint.key: market_ticks:offset
  resource.queue: hot_path
```

Step metadata (minute write):

```yaml
metadata:
  sink.type: dolphindb
  sink.database: dfs://market_hot
  sink.table: minute_base
  sink.mode: append
  resource.queue: hot_path
```

Notes:

- Keep `catalog.tier` and `dataset.tier` aligned for policy defaults.
- Use `governance.classification` to trigger redaction and approval gates.
