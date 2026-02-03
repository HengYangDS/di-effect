# Data Platform - Integration Recommendations

Part of the Data Platform guide. Index: [README.md](README.md)<br>
Back: [../README.md](../README.md)<br>
Spec/Plan/Runner: [13_SPEC_PLAN_RUNNER.md](13_SPEC_PLAN_RUNNER.md)<br>

---

## Contents

- [Selection Principles](#selection-principles)
- [Adapter Contract Quick Map](#adapter-contract-quick-map)
- [Recommended Stacks by Capability](#recommended-stacks-by-capability)
- [Selection Matrix (Quick)](#selection-matrix-quick)
- [Landing Paths (Minimum Viable)](#landing-paths-minimum-viable)
- [Landing Checklist (Minimum)](#landing-checklist-minimum)
- [Landing Templates (Minimal)](#landing-templates-minimal)

**Continued**:
- [Template Checklist (Minimal)](#template-checklist-minimal)
- [What This Guide Does Not Redesign](#what-this-guide-does-not-redesign)

## Selection Principles

> **Goal**: Choose tools that fit the platform contracts with minimal coupling.

Key takeaways:

- Prefer tools with open metadata APIs and stable export formats.
- Avoid overlapping tools for the same capability unless required.
- Start with one tool per layer and integrate via adapters.

## Adapter Contract Quick Map

> **Goal**: Keep integrations consistent with minimal metadata contracts.

| Capability          | Minimal contract keys (examples)                          | Output surface                     |
| ------------------- | --------------------------------------------------------- | ---------------------------------- |
| Lineage             | `lineage.emit`, `inputs/outputs`, `catalog.*`             | lineage events                     |
| Data map/catalog    | `catalog.*`, `schema.*`, `ownership.*`                    | catalog ingest + data map snapshot |
| Data quality        | `quality.*`, `obs.*`                                      | quality reports + signals          |
| BI/semantic layer   | `bi.*`, `catalog.*`, `schema.*`, `quality.profile`        | semantic model + dashboards        |
| Streaming           | `trigger.*`, `checkpoint.*`, `obs.freshness_sla_s`        | stream checkpoints + metrics       |
| Feature store / ML  | `catalog.*`, `schema.*`, `quality.profile`, `lineage.emit`| feature registry + lineage         |
| Data APIs / sharing | `catalog.*`, `governance.*`, `sla.max_duration_s`         | API contract + audit events        |

Notes:

- Contracts remain metadata-only; adapters implement the actual integrations.
- Start with catalog + lineage before adding BI or APIs.
- Policy keys follow the policy registry SSOT; see 02_01_METADATA_POLICY and Appendix A.
- Signals (for example, `quality.pass`, `data.freshness.s`) are emitted metrics, not metadata keys.

## Recommended Stacks by Capability

| Capability            | Suggested options (examples)                | Use when                         |
| --------------------- | ------------------------------------------- | -------------------------------- |
| Lineage events        | OpenLineage + Marquez                        | need portable lineage emission   |
| Metadata/catalog      | DataHub or OpenMetadata or Apache Atlas      | need data map + governance       |
| Data quality          | Great Expectations or Soda Core              | need batch quality validation    |
| BI/analytics           | Tableau / Power BI / Looker; Superset / Metabase | enterprise vs open-source BI |
| Semantic layer        | dbt Semantic Layer or Cube                   | shared metrics + consistent KPIs |

Notes:

- Options are examples, not endorsements.
- Choose based on your governance and deployment model.

## Selection Matrix (Quick)

> **Goal**: Provide a pragmatic selection path without deep design.

| Decision point                 | Default choice                   | When to deviate                   |
| ------------------------------ | -------------------------------- | --------------------------------- |
| Need open lineage standard?    | OpenLineage + Marquez            | strict governance -> Atlas        |
| Need enterprise catalog?       | DataHub or OpenMetadata          | complex policy model -> Atlas     |
| Need open-source BI?           | Superset or Metabase             | enterprise SLAs -> Tableau/Power BI |
| Need shared metric layer?      | dbt Semantic Layer or Cube       | if metrics are app-owned          |
| Need quality checks in CI/CD?  | Great Expectations or Soda Core  | if runtime-only checks suffice    |

## Landing Paths (Minimum Viable)

| Path                     | Steps (minimal)                                                                 |
| ------------------------ | ------------------------------------------------------------------------------- |
| Lineage + data map        | Emit OpenLineage -> ingest into DataHub/OpenMetadata -> render lineage graph    |
| BI + semantic layer       | Curated datasets -> semantic model -> BI dashboards                             |
| Quality + observability   | Quality checks -> metrics + audit events -> alerting + dashboards               |
| API exposure              | Catalog dataset -> apply governance -> publish via API gateway                  |

## Landing Checklist (Minimum)

> **Goal**: Provide a short, practical landing list per capability.

| Capability        | Minimum deliverables                                | Verification signal       |
| ----------------- | --------------------------------------------------- | ------------------------- |
| Lineage           | dataset ids + lineage emit + adapter export         | lineage graph renders     |
| Catalog/data map  | catalog ingest + ownership + schema version         | dataset searchable        |
| BI/semantic layer | curated datasets + `bi.*` metadata + access policy  | dashboard connects        |
| Data quality      | checks + thresholds + gating policy                 | quality pass/fail signal  |
| API/sharing       | access control + audit events + SLA metadata        | audit log entries         |
| Source resilience | ordered candidates + staleness bound                | audit event + freshness ok |

Notes:

- Keep the first landing minimal; expand only after usage is proven.
- Use the same dataset ids across catalog, lineage, and BI.
- The canonical acceptance list is Appendix Q (see [90_APPENDIX.md](90_APPENDIX.md#appendix-q-integration-acceptance-checklist-minimum)).
- Use Appendix R for canary/rollback template (see [90_APPENDIX.md](90_APPENDIX.md#appendix-r-canary-and-rollback-template-minimal)).
- Use Appendix Q.1 for minimal signal names (see [90_APPENDIX.md](90_APPENDIX.md#appendix-q1-signal-dictionary-minimal)).
- Use Appendix Q.2 for default threshold hints (see [90_APPENDIX.md](90_APPENDIX.md#appendix-q2-default-thresholds-minimal)).
- Use Appendix Q.3 for tier-to-threshold mapping (see [90_APPENDIX.md](90_APPENDIX.md#appendix-q3-tier-to-threshold-matrix-minimal)).

**Continued**:
- Align tier-specific acceptance with Appendix Q.3 when landing Gold/Silver/Bronze datasets.

## Landing Templates (Minimal)

> **Goal**: Provide copy-paste starter templates aligned with platform contracts.

Lineage + catalog:

```yaml
pipeline:
  metadata:
    catalog.name: orders_core
    catalog.owner: commerce-analytics
    catalog.tier: gold
    schema.name: orders_v1
    schema.version: 1.0.0
    lineage.emit: true
    ownership.team: data-platform
```

Notes:

- Tiered acceptance gates follow Appendix Q.3.

BI + semantic layer:

```yaml
pipeline:
  metadata:
    catalog.name: orders_mart
    catalog.tier: gold
    bi.model: orders_mart
    bi.metrics: [gmv, order_count]
    bi.workspace: commerce-analytics
    quality.profile: bi
```

Notes:

- BI marts in gold tier must satisfy lineage + quality gates (Appendix Q).

Streaming pipeline:

```yaml
pipeline:
  metadata:
    trigger.type: event
    trigger.source: kafka
    trigger.event: topic://orders
steps:
  - name: ingest_orders
    metadata:
      checkpoint.store.type: redis
      checkpoint.store.uri: redis://checkpoint:6379/0
      checkpoint.key: orders:offset
```

Feature store publish:

```yaml
pipeline:
  metadata:
    catalog.name: features_orders
    catalog.tier: gold
    schema.name: features_v1
    quality.profile: ml_standard
```

Notes:

- Gold tier feature sets must pass PIT snapshot tests.

API exposure:

```yaml
pipeline:
  metadata:
    catalog.name: orders_api
    catalog.tier: gold
    governance.classification: pii
    sla.max_duration_s: 2
    obs.freshness_sla_s: 300
```

Notes:

- Gold tier APIs require audit + SLA compliance.

## Template Checklist (Minimal)

> **Goal**: Provide a single checklist that applies to all templates.

| Item                       | Required for        | Evidence                        |
| -------------------------- | ------------------- | ------------------------------- |
| `catalog.name` + `tier`    | all templates       | catalog entry visible           |
| `schema.name/version`      | datasets/features   | schema registry record          |
| `lineage.emit`             | gold/silver         | lineage export snapshot         |
| `quality.profile`          | gold/silver         | quality report pass             |
| `obs.freshness_sla_s`       | gold/silver         | freshness SLO green             |
| `audit.sink`                | gold + APIs         | audit events received           |
| `source.candidates` + `source.failover.mode` + `source.degrade.*` | multi-source only | audit event + freshness within bound |

Notes:

- Use Appendix Q/Q.3 for tier gate guidance.
- Use Appendix Q.4 for template-to-acceptance mapping (see [90_APPENDIX.md](90_APPENDIX.md#appendix-q4-template-to-acceptance-mapping-minimal)).
- Failover evidence is required only when `source.candidates` is present.
- Evidence should be stored as CI artifacts.

## What This Guide Does Not Redesign

- Vendor-specific deployment architectures.
- Proprietary UI/BI workflow conventions.

---
