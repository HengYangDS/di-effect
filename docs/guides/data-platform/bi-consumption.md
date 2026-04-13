# Data Platform - BI and Consumption

- **Index**: [Data Platform Guide](README.md)
- **Back**: [Guides Index](../README.md)
- **Spec/Plan/Runner**: [Data Platform - Spec/Plan/Runner Architecture](spec-plan-runner.md)
- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform Overview](README.md#data-platform---overview)

## Contents

- [Scope and Principles](#scope-and-principles)
- [Capability Map](#capability-map)
- [Minimal Contracts](#minimal-contracts)
- [Metric Versioning and Definition Governance
  (Minimal)](#metric-versioning-and-definition-governance-minimal)
- [Query Governance and Limits (Minimal)](#query-governance-and-limits-minimal)
- [Integration Patterns](#integration-patterns)
- [What This Guide Does Not Redesign](#what-this-guide-does-not-redesign)

______________________________________________________________________

## Scope and Principles

> **Goal**: Make BI and consumption first-class without coupling core to any BI vendor.

Key takeaways:

- Semantic models and metrics live outside the core and are surfaced via adapters.
- The platform publishes curated datasets; BI tools consume them through views/semantic layers.
- Lineage and governance stay dataset-centric and are emitted by adapters.
- BI integration stays on the same Spec -> Plan -> Run substrate.

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
graph LR
 subgraph Platform["Platform"]
 direction LR
 DSL["Pipeline DSL"]
 Catalog["Catalog Lineage"]
 Sem["Semantic Model"]
 end

 subgraph Serving["Serving"]
 direction LR
 Store["Warehouse/Lake"]
 Cache["Query Cache"]
 end

 subgraph BI["BI and Apps"]
 direction LR
 Dash["Dashboards"]
 Note["Notebooks"]
 Api["Data APIs"]
 end

 DSL --> Store
 Catalog --> Sem
 Store --> Sem
 Store --> Cache --> Dash
 Sem --> Dash
 Sem --> Note
 Sem --> Api
```

______________________________________________________________________

## Capability Map

| Capability       | Minimal definition                        | Boundary                         |
| ---------------- | ----------------------------------------- | -------------------------------- |
| Semantic layer   | consistent metric + dimension definitions | external service + adapters      |
| Metrics registry | canonical KPIs with versioned logic       | catalog/metadata adapters        |
| Data marts       | curated, domain-facing datasets           | pipelines + storage systems      |
| BI workspaces    | dashboards and exploration                | external BI systems              |
| Serving cache    | query acceleration and reuse              | cache engines and query gateways |

______________________________________________________________________

## Minimal Contracts

> **Goal**: Keep BI contractable through metadata without growing the core.

Key takeaways:

- Use `bi.*` to tag semantic models, metrics, and workspaces.
- Use `catalog.*` and `schema.*` to register curated BI datasets.
- Use `quality.*` and `lineage.emit` to gate and trace BI outputs.
- Use `governance.*` and `ownership.*` to enforce access and accountability.

Minimal metadata (pipeline level):

```python
pipeline_meta = {
    "catalog.name": "orders_mart",
    "catalog.owner": "commerce-analytics",
    "catalog.tier": "gold",
    "bi.model": "orders_mart",
    "bi.metrics": ["gmv", "order_count"],
    "bi.workspace": "commerce-analytics",
    "schema.name": "orders_mart_v1",
    "schema.version": "1.2.0",
    "quality.profile": "bi",
    "lineage.emit": True,
    "governance.classification": "pii",
    "governance.region": "cn-hk",
    "governance.redact_keys": ["email"],
    "workload.class": "batch",
    "ownership.team": "data-platform",
    "ownership.contact": "data-platform@company.com",
}
```

Notes:

- Policy keys follow the policy registry SSOT; see 02_01_METADATA_POLICY and Policy DSL - Metadata
  Keys.
- `quality.*` are metadata keys; `quality.pass` is a signal emitted by the quality adapter.

______________________________________________________________________

## Metric Versioning and Definition Governance (Minimal)

> **Goal**: Keep metric definitions stable while allowing evolution.

Key takeaways:

- Treat `bi.model` + `schema.version` as the semantic contract version.
- Use `release.version` to tag metric set promotions.
- Breaking changes require a new `schema.version` and migration window.

| Change type     | Action                      | Evidence       |
| --------------- | --------------------------- | -------------- |
| Add metric      | update `bi.metrics` list    | catalog entry  |
| Rename metric   | add alias + deprecate old   | change notice  |
| Logic change    | bump `schema.version`       | diff report    |
| Breaking change | new `schema.name` + version | migration plan |

Notes:

- Metric registry stays external; keep references in `bi.*`.
- Align deprecation windows with API or dataset versioning.

______________________________________________________________________

## Query Governance and Limits (Minimal)

> **Goal**: Keep BI exploration safe without starving production pipelines.

| Limit       | Default        | Enforcement    | Notes                           |
| ----------- | -------------- | -------------- | ------------------------------- |
| Timeout     | 3s interactive | gateway        | align with `sla.max_duration_s` |
| Max rows    | 100k           | driver/gateway | prevent full scans              |
| Concurrency | per team quota | engine         | tag by `ownership.team`         |
| Cache TTL   | 5-15 min       | cache layer    | avoid repeated heavy queries    |

Notes:

- Use `workload.class=interactive` and `resource.queue` to isolate BI load.
- Limits are service configs; do not add new metadata keys outside the registry.

______________________________________________________________________

## Integration Patterns

| Pattern        | How it works                               | Notes                               |
| -------------- | ------------------------------------------ | ----------------------------------- |
| Semantic views | publish curated views/tables for BI        | simplest for SQL-based BI           |
| Metric adapter | map metrics to catalog and BI metadata     | consistent KPI definitions          |
| Data APIs      | expose datasets as APIs for apps/notebooks | reuse lineage + governance metadata |
| Acceleration   | cache or materialize BI-ready datasets     | prefer pushdown, avoid duplication  |

______________________________________________________________________

## Reference BI Services (Local)

> **Goal**: Provide runnable BI services that consume curated datasets.

Key takeaways:

- These services are optional and run outside the core.
- Compose files live under [tools/bi/](../../../tools/bi/README.md) for quick local validation.

| Service  | Compose                                                                                                                              | URL                     | Default                                  |
| -------- | ------------------------------------------------------------------------------------------------------------------------------------ | ----------------------- | ---------------------------------------- |
| Metabase | [`tools/bi/docker-compose.metabase.yml`](../../../tools/bi/docker-compose.metabase.yml) ([RUN-33](../reference/runbook-registry.md)) | `http://localhost:3002` | first-run setup (use `admin/__SET_ME__`) |
| Superset | [`tools/bi/docker-compose.superset.yml`](../../../tools/bi/docker-compose.superset.yml) ([RUN-33](../reference/runbook-registry.md)) | `http://localhost:8088` | `admin/__SET_ME__`                       |

Notes:

- Keep BI metadata (`bi.*`) in pipeline metadata to enable discovery.
- Pin image versions and configure external DBs for production deployments.

______________________________________________________________________

## Stage 2 PoC Reference

> **Goal**: Provide a runnable anchor that emits BI metadata.

Key takeaways:

- Stage 2 governance PoC emits `bi.*` metadata alongside catalog and lineage.
- `di_effect_data.bi.build_bi_contract` materializes a BI contract from pipeline metadata.

Example:

- [`examples/advanced_production/governance.py`](../../../examples/advanced_production/governance.py)

______________________________________________________________________

## What This Guide Does Not Redesign

- BI tool choice, UI conventions, or semantic engine implementations.
- OLAP engine internals or query optimizer design.
- Vendor-specific caching or dashboard runtime behavior.
