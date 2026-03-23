# Data Platform - Quant Blueprint (Centralized, Non-Colo)

- **Index**: [Data Platform Guide](README.md)
- **Back**: [Guides Index](../README.md)
- **Spec/Plan/Runner**: [Data Platform - Spec/Plan/Runner Architecture](13_SPEC_PLAN_RUNNER.md)
- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform Overview](00_INTRO/02_OVERVIEW.md)

---

## Section Index

This document is split into focused sections:

- [Contents](16_QUANT_PLATFORM_BLUEPRINT/01_CONTENTS.md)
- [Scope and Inputs](16_QUANT_PLATFORM_BLUEPRINT/02_SCOPE_AND_INPUTS.md)
- [Architecture Assessment](16_QUANT_PLATFORM_BLUEPRINT/03_ARCHITECTURE_ASSESSMENT.md)
- [Core Value and Design
  Highlights](16_QUANT_PLATFORM_BLUEPRINT/04_CORE_VALUE_AND_DESIGN_HIGHLIGHTS.md)
- [Enterprise Value](16_QUANT_PLATFORM_BLUEPRINT/05_ENTERPRISE_VALUE.md)
- [Quant Scenario Fit (Pros and
  Cons)](16_QUANT_PLATFORM_BLUEPRINT/06_QUANT_SCENARIO_FIT_PROS_AND_CONS.md)
- [Target Architecture](16_QUANT_PLATFORM_BLUEPRINT/07_TARGET_ARCHITECTURE.md)
- [Data Flow and Storage](16_QUANT_PLATFORM_BLUEPRINT/08_DATA_FLOW_AND_STORAGE.md)
- [Serving Strategy and Consumer
  SLAs](16_QUANT_PLATFORM_BLUEPRINT/09_SERVING_STRATEGY_AND_CONSUMER_SLAS.md)
- [Data Tiering and Retention](16_QUANT_PLATFORM_BLUEPRINT/10_DATA_TIERING_AND_RETENTION.md)
- [Dataset Scale Plan (200 -> 1000)](16_QUANT_PLATFORM_BLUEPRINT/11_DATASET_SCALE_PLAN_200_1000.md)
- [Retention and Cost Envelope](16_QUANT_PLATFORM_BLUEPRINT/12_RETENTION_AND_COST_ENVELOPE.md)
- [Hot Path (5s) and Patch
  Semantics](16_QUANT_PLATFORM_BLUEPRINT/13_HOT_PATH_5S_AND_PATCH_SEMANTICS.md)
- [Hot Path Metadata Template](16_QUANT_PLATFORM_BLUEPRINT/14_HOT_PATH_METADATA_TEMPLATE.md)
- [Layer 2 and 3 Metadata Templates](16_QUANT_PLATFORM_BLUEPRINT/15_L2_L3_METADATA_TEMPLATES.md)
- [PIT Backfill Run Template](16_QUANT_PLATFORM_BLUEPRINT/16_PIT_BACKFILL_RUN_TEMPLATE.md)
- [PIT Backfill Acceptance Gates](16_QUANT_PLATFORM_BLUEPRINT/17_PIT_BACKFILL_ACCEPTANCE_GATES.md)
- [DolphinDB DDL (Hot Path)](16_QUANT_PLATFORM_BLUEPRINT/18_DOLPHINDB_DDL_HOT_PATH.md)
- [Orchestration Skeletons (Hot and
  Cold)](16_QUANT_PLATFORM_BLUEPRINT/19_ORCHESTRATION_SKELETONS_HOT_AND_COLD.md)
- [Governance, Lineage, Data Map
  (Definitions)](16_QUANT_PLATFORM_BLUEPRINT/20_GOVERNANCE_LINEAGE_DATA_MAP_DEFINITIONS.md)
- [Multi-Tenancy and Access
  Control](16_QUANT_PLATFORM_BLUEPRINT/21_MULTI_TENANCY_AND_ACCESS_CONTROL.md)
- [Field-Level Redaction Matrix](16_QUANT_PLATFORM_BLUEPRINT/22_FIELD_LEVEL_REDACTION_MATRIX.md)
- [SLA Runbook and Degradation](16_QUANT_PLATFORM_BLUEPRINT/23_SLA_RUNBOOK_AND_DEGRADATION.md)
- [Concrete Examples (Framework in
  Action)](16_QUANT_PLATFORM_BLUEPRINT/24_CONCRETE_EXAMPLES_FRAMEWORK_IN_ACTION.md)
- [Team Plan (12 to 15, No Leader)](16_QUANT_PLATFORM_BLUEPRINT/25_TEAM_PLAN_12_TO_15_NO_LEADER.md)
- [Team With Agents and Frontier
  Tech](16_QUANT_PLATFORM_BLUEPRINT/26_TEAM_WITH_AGENTS_AND_FRONTIER_TECH.md)
- [Cost Model (First-Tier, Top
  Quant)](16_QUANT_PLATFORM_BLUEPRINT/27_COST_MODEL_FIRST_TIER_TOP_QUANT.md)
- [Next Steps](16_QUANT_PLATFORM_BLUEPRINT/28_NEXT_STEPS.md)

For cross-links and navigation, use the section index above.

## Contents

- **Status**: Active

- **Last Updated**: 2026-03-01

- **Reference map**: [Data Platform - Quant Blueprint (Centralized,
  Non-Colo)](../16_QUANT_PLATFORM_BLUEPRINT.md)

- [Scope and Inputs](02_SCOPE_AND_INPUTS.md)

- [Architecture Assessment](03_ARCHITECTURE_ASSESSMENT.md)

- [Core Value and Design Highlights](04_CORE_VALUE_AND_DESIGN_HIGHLIGHTS.md)

- [Enterprise Value](05_ENTERPRISE_VALUE.md)

- [Quant Scenario Fit (Pros and Cons)](06_QUANT_SCENARIO_FIT_PROS_AND_CONS.md)

- [Target Architecture](07_TARGET_ARCHITECTURE.md)

- [Data Flow and Storage](08_DATA_FLOW_AND_STORAGE.md)

- [Serving Strategy and Consumer SLAs](09_SERVING_STRATEGY_AND_CONSUMER_SLAS.md)

- [Data Tiering and Retention](10_DATA_TIERING_AND_RETENTION.md)

- [Dataset Scale Plan (200 -> 1000)](11_DATASET_SCALE_PLAN_200_1000.md)

- [Retention and Cost Envelope](12_RETENTION_AND_COST_ENVELOPE.md)

- [Hot Path (5s) and Patch Semantics](13_HOT_PATH_5S_AND_PATCH_SEMANTICS.md)

- [Hot Path Metadata Template](14_HOT_PATH_METADATA_TEMPLATE.md)

- [Layer 2 and 3 Metadata Templates](15_L2_L3_METADATA_TEMPLATES.md)

- [PIT Backfill Run Template](16_PIT_BACKFILL_RUN_TEMPLATE.md)

- [PIT Backfill Acceptance Gates](17_PIT_BACKFILL_ACCEPTANCE_GATES.md)

- [DolphinDB DDL (Hot Path)](18_DOLPHINDB_DDL_HOT_PATH.md)

- [Orchestration Skeletons (Hot and Cold)](19_ORCHESTRATION_SKELETONS_HOT_AND_COLD.md)

- [Governance, Lineage, Data Map (Definitions)](20_GOVERNANCE_LINEAGE_DATA_MAP_DEFINITIONS.md)

- [Multi-Tenancy and Access Control](21_MULTI_TENANCY_AND_ACCESS_CONTROL.md)

- [Field-Level Redaction Matrix](22_FIELD_LEVEL_REDACTION_MATRIX.md)

- [SLA Runbook and Degradation](23_SLA_RUNBOOK_AND_DEGRADATION.md)

- [Concrete Examples (Framework in Action)](24_CONCRETE_EXAMPLES_FRAMEWORK_IN_ACTION.md)

- [Team Plan (12 to 15, No Leader)](25_TEAM_PLAN_12_TO_15_NO_LEADER.md)

- [Team With Agents and Frontier Tech](26_TEAM_WITH_AGENTS_AND_FRONTIER_TECH.md)

- [Cost Model (First-Tier, Top Quant)](27_COST_MODEL_FIRST_TIER_TOP_QUANT.md)

- [Next Steps](28_NEXT_STEPS.md)

## Scope and Inputs

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Quant Blueprint (Centralized,
  Non-Colo)](../16_QUANT_PLATFORM_BLUEPRINT.md)

> **Goal**: Capture the centralized (non-colo) quant data platform assumptions and constraints.

Inputs (confirmed):

- Data domains: tick, snapshot, minute, daily, fundamentals, analyst, supply chain, industry, news,
  virtual positions.
- Data scale: ~200 datasets today, growing to ~1000.
- Upstream sources: MySQL sync, FTP, object storage, API, files, intraday transfer, colo backhaul.
- Core storage: DolphinDB as the unified warehouse with PIT; object storage and file storage for
  cold.
- Orchestration: Airflow 3 and Dagster; runtime on K8s and VM pools.
- SLA: tick/snapshot/minute \<= 5 seconds end-to-end; batch latency less strict.
- Availability: high availability; PIT correctness mandatory.
- Governance: field-level access control, lineage, data map.
- Consumers: data analysis, data mining, strategy research, live trading, risk, reporting, data
  service API.
- Budget: data 20M RMB, people 20M RMB, other 10M RMB; hybrid cloud.

This blueprint focuses on the centralized layer. L0 colo ultra-low latency is outside the scope and
feeds the centralized hot path.

## Architecture Assessment

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Quant Blueprint (Centralized,
  Non-Colo)](../16_QUANT_PLATFORM_BLUEPRINT.md)

> **Goal**: Evaluate the architecture and the extension package layout.

Key points:

- The kernel is small and stable (core, compat, stdlib) and all integrations live in extensions.
- Data platform DSL, orchestration adapters, governance, and observability are additive, not
  intrusive.
- Package layering is sensible: domain packages depend on core, not the other way around.

Package grouping (condensed):

| Group            | Packages (examples)                                                 | Role                              | Assessment                                   |
| ---------------- | ------------------------------------------------------------------- | --------------------------------- | -------------------------------------------- |
| Kernel           | di-effect-core, di-effect-compat, di-effect-stdlib                  | deterministic runtime             | clear boundaries, good stability             |
| Platform DSL     | di-effect-data, di-effect-dataeng                                   | spec + policy + data workflows    | reasonable split between DSL and engineering |
| Orchestration    | di-effect-orchestration                                             | scheduler adapters                | correct isolation of schedulers              |
| Governance + obs | di-effect-governance, di-effect-observability, di-effect-security   | audit, lineage, access control    | good separation, avoid cross-coupling        |
| Integration      | di-effect-db, di-effect-cloud, di-effect-api, di-effect-stream      | IO, storage, messaging            | aligned to adapter model                     |
| Compute          | di-effect-distributed, di-effect-dataframe                          | distributed compute, dataframe IO | optional by design                           |
| Other            | di-effect-events, di-effect-reactive, di-effect-saga, di-effect-web | optional patterns                 | ok as long as kept optional                  |

Risks to watch:

- Extension sprawl can create overlap. Enforce package metadata policy and direct-import rules.
- Governance and observability need strong versioning discipline because they cut across services.
- Ensure adapters do not leak vendor runtime behavior into core semantics.

## Core Value and Design Highlights

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Quant Blueprint (Centralized,
  Non-Colo)](../16_QUANT_PLATFORM_BLUEPRINT.md)

> **Goal**: Summarize why this architecture is valuable.

Core value:

- Deterministic Spec -> Plan -> Run ensures reproducible data production.
- Policy-first metadata turns governance, quality, and SLOs into contracts.
- Adapter parity allows Airflow, Dagster, and local runs to behave the same.
- PIT and CDC provide auditability and safe backfill under overwrite sources.
- The same runtime can serve batch, streaming, and hybrid without semantic drift.

Design highlights:

- Strict separation between kernel and adapters.
- Late data is handled by patches, not by mutating hot data.
- Multi-scenario reuse (data platform as reference scenario).
- Structured event envelopes enable lineage and audit without ad hoc logging.

## Enterprise Value

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Quant Blueprint (Centralized,
  Non-Colo)](../16_QUANT_PLATFORM_BLUEPRINT.md)

> **Goal**: Explain the real value in enterprise use.

Enterprise outcomes:

- Compliance ready: traceability from source to consumer with PIT and lineage.
- Lower integration risk: adapters isolate vendor systems.
- Faster onboarding: specs and metadata standardize new pipelines.
- Lower incident cost: PIT + backfill make recovery deterministic.
- Multi-tenant governance: access and redaction are policy-driven.

## Quant Scenario Fit (Pros and Cons)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Quant Blueprint (Centralized,
  Non-Colo)](../16_QUANT_PLATFORM_BLUEPRINT.md)

> **Goal**: Evaluate fit for the stated quant platform constraints.

Pros:

- PIT correctness aligns with backtest and audit requirements.
- Hot path patching matches strict latency with later correction.
- DolphinDB in-db compute fits factor and time-series workloads.
- Orchestrator neutrality aligns with Airflow + Dagster mixed usage.

Cons and mitigations:

| Risk                       | Impact                                | Mitigation                                    |
| -------------------------- | ------------------------------------- | --------------------------------------------- |
| 5s SLA on centralized path | burst delays on backhaul or compute   | strict budget + degrade policy + patch tables |
| Governance overhead        | slower delivery if enforced too early | phase in strict policies, use profiles        |
| Multi-tenant in shared DB  | row/column policy complexity          | tenant_id + dataset_id + view-level filters   |
| Dataset growth to 1000     | metadata and lineage scale pressure   | automated catalog sync, owner enforcement     |

## Target Architecture

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Quant Blueprint (Centralized,
  Non-Colo)](../16_QUANT_PLATFORM_BLUEPRINT.md)

> **Goal**: Provide a concrete target for the centralized platform.

Layered view:

| Layer | SLA        | Scope                | Examples                      | Notes            |
| ----- | ---------- | -------------------- | ----------------------------- | ---------------- |
| L0    | sub-second | colo proximity       | raw feed, order book          | separate system  |
| L1    | \<= 5s     | centralized hot path | tick, quote, snapshot, minute | strict SLA       |
| L2    | 1-5 min    | intraday enrich      | news, analyst, supply chain   | patch L1 if late |
| L3    | T+0/T+1    | batch and audit      | fundamentals, corp actions    | PIT final        |

High-level flow:

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
  Sources["Sources"] --> Landing["Landing"] --> ODS["ODS (PIT)"] --> Curated["Curated"] --> Serving["Serving"] --> Exports["Exports"]
  classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
  class Sources,Landing,ODS,Curated,Serving,Exports step
```

L1 is fast and minimal. L2/L3 enforce full quality and finalize PIT.

## Data Flow and Storage

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Quant Blueprint (Centralized,
  Non-Colo)](../16_QUANT_PLATFORM_BLUEPRINT.md)

> **Goal**: Align storage tiers and data flow with PIT and SLA.

Storage strategy:

- DolphinDB ODS and curated layers are the primary system of record.
- Cold storage uses object store and file storage; DolphinDB retains hot windows.
- Exports include NumPy memmap for research and strategy simulators.

Data flow:

1. Ingest raw (MySQL, FTP, object storage, API, intraday transfer).
1. Normalize schema and time fields; persist to ODS tables.
1. Merge CDC and snapshot to PIT zipper tables (L3 final).
1. Build curated views and derived datasets.
1. Export to consumers (API, memmap, BI, risk).

## Serving Strategy and Consumer SLAs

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

## Data Tiering and Retention

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Quant Blueprint (Centralized,
  Non-Colo)](../16_QUANT_PLATFORM_BLUEPRINT.md)

> **Goal**: Provide baseline retention and storage classes for quant datasets.

Baseline tiering (adjust by volume and budget):

| Dataset type        | Hot store (DolphinDB) | Warm store (DolphinDB compressed) | Cold store               | Baseline retention |
| ------------------- | --------------------- | --------------------------------- | ------------------------ | ------------------ |
| tick/quote/snapshot | 7-30 days             | 90-180 days                       | object storage (Parquet) | 3-5 years          |
| minute bars         | 180-365 days          | 2-3 years                         | object storage           | 5+ years           |
| daily bars + adj    | 3+ years              | 5+ years                          | object storage           | 7+ years           |
| fundamentals        | 3+ years              | 5+ years                          | object storage           | 7+ years           |
| analyst/news        | 90-180 days           | 1-2 years                         | object storage           | 3+ years           |
| PIT meta (zipper)   | 3+ years              | 5+ years                          | object storage           | 7+ years           |
| lineage/catalog     | 1+ years              | 2+ years                          | object storage           | 3+ years           |

Policy hooks:

- `catalog.tier` drives storage class and access tier.
- `lifecycle.retention_days` controls hot and warm retention.
- `lifecycle.archive_uri` points to cold storage location.

Notes:

- Hot retention is tuned for SLA and query latency, not for compliance.
- Cold storage is the audit anchor for long history and replays.

## Dataset Scale Plan (200 -> 1000)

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

## Retention and Cost Envelope

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Quant Blueprint (Centralized,
  Non-Colo)](../16_QUANT_PLATFORM_BLUEPRINT.md)

> **Goal**: Provide a domain-level retention and cost control baseline.

Envelope by domain (baseline, adjust per tier):

| Domain              | Hot retention | Warm retention | Cold retention | Cost driver     | Guardrail                 |
| ------------------- | ------------- | -------------- | -------------- | --------------- | ------------------------- |
| tick/quote/snapshot | 7-30 days     | 90-180 days    | 3-5 years      | raw volume      | compress + strict hot TTL |
| minute bars         | 180-365 days  | 2-3 years      | 5+ years       | query volume    | downsample + cache        |
| daily bars + adj    | 3+ years      | 5+ years       | 7+ years       | low volume      | keep full history         |
| fundamentals        | 3+ years      | 5+ years       | 7+ years       | long history    | PIT compaction            |
| alternative data    | 90-180 days   | 1-2 years      | 3+ years       | schema drift    | schema version gates      |
| governance/lineage  | 1+ years      | 2+ years       | 3+ years       | metadata growth | index pruning             |

Budget anchors:

- Data budget: 20M RMB; treat as annual storage + vendor + egress pool.
- Aim to keep hot store \<= 20-30% of data budget; cold store \<= 40-50%.
- Reserve 10-15% for replays and backfills.

Policy bindings:

- `lifecycle.retention_days` defines hot/warm TTL.
- `lifecycle.archive_uri` defines cold storage location.
- `catalog.tier` sets default retention + SLOs; override only with approval.

Notes:

- Always measure actual dataset size before extending hot retention.
- Use `resource.queue` and `resource.concurrency` caps to limit expensive backfills.

## Hot Path (5s) and Patch Semantics

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Quant Blueprint (Centralized,
  Non-Colo)](../16_QUANT_PLATFORM_BLUEPRINT.md)

> **Goal**: Keep L1 under 5s without sacrificing correctness.

Hot path:

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
  Ingest["Ingest"] --> Normalize["Normalize"] --> Dedupe["Dedupe"] --> Window["Stream window"] --> Base["Minute base v0"] --> Publish["Publish"] --> Patch["Patch v1+"]
  classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
  class Ingest,Normalize,Dedupe,Window,Base,Publish,Patch step
```

Rules:

- v0 minute bars are published within 5s of the minute end.
- Late events are written to patch tables with monotonic patch_version.
- Consumers read base + latest patch; L3 finalizes PIT correctness.
- Watermarks are externalized and controlled by SLA policy.

## Hot Path Metadata Template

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

## Layer 2 and 3 Metadata Templates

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

## PIT Backfill Run Template

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Quant Blueprint (Centralized,
  Non-Colo)](../16_QUANT_PLATFORM_BLUEPRINT.md)

> **Goal**: Provide a minimal, auditable backfill run template for PIT datasets.

Backfill request (inputs):

```yaml
run:
  dataset_id: ds://market/minute_pit
  backfill.window: 2026-02-01/2026-02-02
  backfill.event_window: PT2H
  backfill.max_runs: 2
  backfill.late_policy: patch
  checkpoint.key: market_ticks:offset
  release.version: 2026.1
  ownership.team: platform
```

Backfill pipeline metadata (example):

```yaml
metadata:
  catalog.name: minute_pit_backfill
  catalog.owner: data-platform
  catalog.tier: gold
  dataset.id: ds://market/minute_pit
  dataset.tier: gold
  governance.classification: internal
  ownership.team: platform
  quality.profile: governance
  backfill.window: 2026-02-01/2026-02-02
  backfill.event_window: PT2H
  backfill.max_runs: 2
  backfill.late_policy: patch
  release.version: 2026.1
```

Backfill steps (minimal):

1. Freeze patch writes for the target window.
1. Recompute minute bars from tick/quote sources.
1. Write patch rows with incremented `patch_version`.
1. Validate `quality.pass`, `pit.gap.count`, and parity diff.
1. Resume patch writes and emit lineage + audit events.

Outputs and evidence:

- Diff report: `quality.diff_pct`, `data.volume.rows`.
- Audit events: `audit.backfill_started`, `audit.backfill_completed`.
- Data map update: `catalog.status=green` when checks pass.

Notes:

- Keep backfill windows small; avoid overlapping runs.
- Always include `release.version` and `ownership.team` in audit payloads.

## PIT Backfill Acceptance Gates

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

## DolphinDB DDL (Hot Path)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Quant Blueprint (Centralized,
  Non-Colo)](../16_QUANT_PLATFORM_BLUEPRINT.md)

> **Goal**: Provide a consistent hot path schema baseline.

DDL sketch (example, adjust partitioning and column sets as needed):

```text
dbDate = database("", RANGE, 2020.01.01..2030.12.31)
dbSym = database("", HASH, [SYMBOL, 1024])
dbHot = database("dfs://market_hot", COMPO, [dbDate, dbSym])
dbMeta = database("dfs://meta", HASH, [STRING, 16])

tick_schema = table(1:0,
  `symbol`event_time`seq`event_id`price`size`side`exch`ingest_time`source`tenant_id`dataset_id`schema_version`valid_from`valid_to`is_current,
  [SYMBOL, TIMESTAMP, LONG, STRING, DOUBLE, LONG, CHAR, SYMBOL, TIMESTAMP, SYMBOL, SYMBOL, SYMBOL, SYMBOL, TIMESTAMP, TIMESTAMP, BOOL]
)
dbHot.createPartitionedTable(tick_schema, `tick_ods, `event_time`symbol)

quote_schema = table(1:0,
  `symbol`event_time`bid_px1`bid_sz1`ask_px1`ask_sz1`bid_cnt1`ask_cnt1`ingest_time`source`tenant_id`dataset_id`schema_version`valid_from`valid_to`is_current,
  [SYMBOL, TIMESTAMP, DOUBLE, LONG, DOUBLE, LONG, INT, INT, TIMESTAMP, SYMBOL, SYMBOL, SYMBOL, SYMBOL, TIMESTAMP, TIMESTAMP, BOOL]
)
dbHot.createPartitionedTable(quote_schema, `quote_ods, `event_time`symbol)

snapshot_schema = table(1:0,
  `symbol`event_time`bid_px1`bid_sz1`ask_px1`ask_sz1`last_px`last_sz`volume`turnover`ingest_time`source`tenant_id`dataset_id`schema_version`valid_from`valid_to`is_current,
  [SYMBOL, TIMESTAMP, DOUBLE, LONG, DOUBLE, LONG, DOUBLE, LONG, LONG, DOUBLE, TIMESTAMP, SYMBOL, SYMBOL, SYMBOL, SYMBOL, TIMESTAMP, TIMESTAMP, BOOL]
)
dbHot.createPartitionedTable(snapshot_schema, `snapshot_ods, `event_time`symbol)

minute_base_schema = table(1:0,
  `symbol`minute_ts`open`high`low`close`vwap`volume`turnover`trade_count`event_count`watermark`patch_version`quality_status`tenant_id`dataset_id`ingest_time,
  [SYMBOL, TIMESTAMP, DOUBLE, DOUBLE, DOUBLE, DOUBLE, DOUBLE, LONG, DOUBLE, LONG, LONG, INT, INT, SYMBOL, SYMBOL, TIMESTAMP]
)
dbHot.createPartitionedTable(minute_base_schema, `minute_base, `minute_ts`symbol)

minute_patch_schema = table(1:0,
  `symbol`minute_ts`patch_version`open`high`low`close`vwap`volume`turnover`trade_count`event_count`patch_reason`tenant_id`dataset_id`patch_time,
  [SYMBOL, TIMESTAMP, INT, DOUBLE, DOUBLE, DOUBLE, DOUBLE, DOUBLE, LONG, DOUBLE, LONG, LONG, SYMBOL, SYMBOL, SYMBOL, TIMESTAMP]
)
dbHot.createPartitionedTable(minute_patch_schema, `minute_patch, `minute_ts`symbol)

hot_watermark_schema = table(1:0,
  `job`watermark_ts`event_lag_ms`ingest_lag_ms`updated_at,
  [STRING, TIMESTAMP, LONG, LONG, TIMESTAMP]
)
dbMeta.createPartitionedTable(hot_watermark_schema, `hot_watermark, `job)
```

Notes:

- For high-cardinality tenant IDs, use STRING instead of SYMBOL.
- Keep tick data retention shorter; archive to object storage after PIT reconcile.
- Patch tables are append-only; do not rewrite hot data.

## Orchestration Skeletons (Hot and Cold)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Quant Blueprint (Centralized,
  Non-Colo)](../16_QUANT_PLATFORM_BLUEPRINT.md)

> **Goal**: Show minimal orchestration layouts for L1 and L3.

Dagster (L1 hot path, micro-batch):

```python
from dagster import asset, Definitions


@asset
def ingest_tick_events(context):
    context.log.info("Read tick stream, write tick_ods")


@asset
def minute_base_v0(ingest_tick_events):
    return "minute_base written"


@asset
def minute_patch(minute_base_v0):
    return "minute_patch written"


@asset
def hot_sla_monitor(minute_base_v0):
    return {"hot.e2e_latency_ms": 0}


defs = Definitions(
    assets=[ingest_tick_events, minute_base_v0, minute_patch, hot_sla_monitor]
)
```

Airflow (L3 nightly reconcile and PIT final):

```python
from airflow import DAG
from airflow.operators.python import PythonOperator
from datetime import datetime


def reconcile_minute_patch():
    pass


def pit_finalize():
    pass


with DAG(
    "hot_path_reconcile", start_date=datetime(2026, 1, 1), schedule="0 3 * * *"
) as dag:
    t1 = PythonOperator(
        task_id="reconcile_minute_patch", python_callable=reconcile_minute_patch
    )
    t2 = PythonOperator(task_id="pit_finalize", python_callable=pit_finalize)
    t1 >> t2
```

Notes:

- L1 uses dedicated queues and resource caps (`resource.queue=hot_path`).
- L3 runs during low-traffic windows; backfills are gated by PIT checks.


- [tools/dagster/flows/repo.py](../../../../../tools/dagster/flows/repo.py) - hot path L1 skeleton
  job.
- [tools/airflow/dags/hot_path_reconcile_dag.py](../../../../../tools/airflow/dags/hot_path_reconcile_dag.py)
  \- L3 reconcile + PIT finalize DAG.

## Governance, Lineage, Data Map (Definitions)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Quant Blueprint (Centralized,
  Non-Colo)](../16_QUANT_PLATFORM_BLUEPRINT.md)

> **Goal**: Clarify the three platform governance surfaces.

Governance:

- Access control (dataset, row, and field level).
- Classification and redaction policies.
- Audit trails, retention, and compliance checks.

Lineage:

- Dataset and column lineage from source to sink.
- Runtime lineage emitted from each step execution.
- Supports impact analysis and backfill safety.

Data map:

- Catalog of datasets, ownership, SLAs, and quality status.
- Searchable metadata, not only schema.
- Used by analysts, risk, and data services.

## Multi-Tenancy and Access Control

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Quant Blueprint (Centralized,
  Non-Colo)](../16_QUANT_PLATFORM_BLUEPRINT.md)

> **Goal**: Ensure tenant isolation without over-fragmenting storage.

Baseline model:

- `tenant_id` and `dataset_id` exist on every table.
- Dataset and tenant access are enforced in view layers and APIs.
- Field-level redaction uses governance metadata (`governance.*` keys).

Options:

- Logical isolation: shared tables + row/column policies.
- Physical isolation: per-tenant databases for top-tier tenants.
- Hybrid: critical datasets get physical isolation; others are shared.

Enforcement points:

- Ingestion tags `tenant_id` and `dataset_id` on all rows.
- Serving views filter by `tenant_id` and apply `governance.redact_keys`.
- API layer enforces RBAC/ABAC using `ownership.team`, classification, and residency.

Access matrix (quant example):

| Role       | Gold (hot)              | Silver (core) | Bronze (experimental) | PII                  |
| ---------- | ----------------------- | ------------- | --------------------- | -------------------- |
| Research   | read                    | read          | read                  | deny unless approved |
| Mining     | read                    | read          | read/write            | deny unless approved |
| Trading    | read (latency-critical) | read          | deny                  | deny                 |
| Risk       | read                    | read          | read                  | masked               |
| Platform   | admin                   | admin         | admin                 | approved             |
| Ops        | infra only              | infra only    | infra only            | deny                 |
| Governance | audit                   | audit         | audit                 | approved             |

Notes:

- Align with RBAC/ABAC guidance in
  [Data Platform - Governance and Observability](../06_GOVERNANCE_OBSERVABILITY.md).
- Use `catalog.tier`, `governance.classification`, and `governance.region` as ABAC conditions.

Field-level redaction (example):

```text
select symbol, event_time,
  iif(hasAccess(user, "pii"), price, NULL) as price
from snapshot_ods
where tenant_id = $tenant_id
```

## Field-Level Redaction Matrix

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Quant Blueprint (Centralized,
  Non-Colo)](../16_QUANT_PLATFORM_BLUEPRINT.md)

> **Goal**: Standardize column visibility by classification.

Baseline matrix (example):

| Classification | Example fields                        | Default access | Redaction    | Notes                     |
| -------------- | ------------------------------------- | -------------- | ------------ | ------------------------- |
| public         | symbol, trade_date                    | allow          | none         | safe for broad sharing    |
| internal       | price, volume, vwap                   | allow          | none         | internal usage only       |
| confidential   | order_id, position_id                 | restricted     | mask         | requires role + approval  |
| pii            | account_id, client_name, email, phone | deny           | hash or null | approval + audit required |

Redaction policy (example):

```yaml
metadata:
  governance.classification: pii
  governance.redact_keys: [account_id, client_name, email, phone, ip_address]
```

Rules:

- Use `governance.classification` to select the default redaction policy.
- Apply redaction at view and API layers, not in raw storage.
- Use hash for joinable fields; use mask or null for display-only fields.
- Unknown classifications default to deny in production.

Redaction examples (field-level):

```text
-- Joinable identifiers (stable hash)
account_id_hash = sha256(account_id || ':' || tenant_id)

-- Display-only fields (mask)
client_name_masked = substr(client_name, 1, 1) + "***"
phone_masked = substr(phone, 1, 3) + "****" + substr(phone, len(phone) - 3, 4)

-- High-risk PII (null)
email_redacted = NULL
ip_address_redacted = NULL
```

Implementation notes:

- Use a consistent hash to keep joins reproducible across datasets.
- Keep masking deterministic for audit; avoid reversible encryption for public views.
- Store raw PII only in restricted zones; downstream views should never expose it.

## SLA Runbook and Degradation

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Quant Blueprint (Centralized,
  Non-Colo)](../16_QUANT_PLATFORM_BLUEPRINT.md)

> **Goal**: Keep the 5s SLA stable under load.

SLA budget:

- ingest \<= 1s
- normalize + dedupe \<= 1s
- aggregate + write \<= 2s
- publish \<= 1s

Monitor signals:

- `hot.e2e_latency_ms` (p95, p99)
- `hot.watermark_lag_ms`
- `hot.ingest_lag_ms`
- `hot.publish_fail_rate`

Degradation ladder (ordered):

1. Drop heavy metrics from L1 (keep OHLCV only).
1. Increase watermark temporarily (reduce late-event stalls).
1. Reduce patch frequency, batch patch writes.
1. Defer non-critical L2 enrich until L1 stabilizes.
1. Trigger L3 backfill and reconcile.

Operational detail:
[Data Platform - Operations Runbook - Hot Path SLA
(5s)](../07_OPERATIONS/07_HOT_PATH_SLA_RUNBOOK.md).

## Concrete Examples (Framework in Action)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Quant Blueprint (Centralized,
  Non-Colo)](../16_QUANT_PLATFORM_BLUEPRINT.md)

> **Goal**: Show how the framework executes real pipelines.

Example A: tick to minute to memmap (L1 + export)

- Ingest tick -> minute aggregation -> publish minute_base + patch -> export memmap.
- The same PipelineSpec runs locally and exports to Dagster for production.
- Evidence: `examples/advanced_production/streaming.py`.

Example B: fundamentals PIT + daily factors (L3)

- Snapshot + CDC -> ODS zipper -> PIT query -> factor calculation -> export.
- Ensures as-of correctness for backtests and audits.
- Evidence: `examples/advanced_production/monitoring.py`.

Example C: intraday news and analyst notes (L2 patch)

- Ingest news -> enrich -> attach to symbol/time -> patch minute metadata table.
- L1 stays fast; L2 delivers context and is corrected by PIT later.

## Team Plan (12 to 15, No Leader)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Quant Blueprint (Centralized,
  Non-Colo)](../16_QUANT_PLATFORM_BLUEPRINT.md)

> **Goal**: Provide a phased organization plan that scales to 15.

Observation:

- The earlier 3 + 3 + 4 + 1 + 2 layout totals 13, not 12.
- For 12, governance should be part-time in analysis until demand grows.

Phase 1 (12 people):

| Group                        | FTE | Focus                                      |
| ---------------------------- | --- | ------------------------------------------ |
| Platform                     | 3   | DSL, orchestration adapters, data services |
| Data engineering             | 3   | ingestion, CDC/PIT, DolphinDB modeling     |
| Research (analysis + mining) | 4   | analysis, mining, quality rules, ownership |
| Infra and ops                | 2   | K8s/VM, storage, monitoring, on-call       |

Phase 2 (15 people, separate analysis and mining):

| Group                 | FTE | Focus                                             |
| --------------------- | --- | ------------------------------------------------- |
| Platform + governance | 3   | platform runtime, metadata, governance automation |
| Data engineering      | 3   | ingestion, CDC/PIT, batch pipelines               |
| Analytics             | 3   | data products, BI, data quality ownership         |
| Mining                | 3   | feature research, intraday signals, model data    |
| Infra and ops         | 3   | SRE, storage, cost control, on-call               |

Ops responsibility:

- Infra and ops owns runtime reliability and incident response.
- Platform and data engineering own data incidents and backfills.
- A shared on-call rotation is required for trading hours.

## Team With Agents and Frontier Tech

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Quant Blueprint (Centralized,
  Non-Colo)](../16_QUANT_PLATFORM_BLUEPRINT.md)

> **Goal**: Estimate staffing impact when using strong automation.

With agent assistance:

- Automate DSL generation, schema checks, and data map population.
- Reduce 2-3 FTE by shifting manual QA and catalog work to agents.
- Keep ops headcount stable; availability and SLAs do not compress.

Suggested range:

- 12 to 13 people (no leader) with mature automation.
- 10 to 11 only if scope is restricted or SLAs are relaxed.

## Cost Model (First-Tier, Top Quant)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Quant Blueprint (Centralized,
  Non-Colo)](../16_QUANT_PLATFORM_BLUEPRINT.md)

> **Goal**: Provide an all-in cost estimate (cash + bonus + benefits).

Assumptions:

- Total comp includes base, bonus, benefits, employer social costs, equipment.
- Seniority is mixed; not all staff are senior.

15 people (no leader) baseline:

| Group                 | FTE | Total comp per person (RMB) | Subtotal (RMB) |
| --------------------- | --- | --------------------------- | -------------- |
| Platform + governance | 3   | 1.2M to 1.8M                | 3.6M to 5.4M   |
| Data engineering      | 3   | 1.1M to 1.6M                | 3.3M to 4.8M   |
| Analytics             | 3   | 0.8M to 1.2M                | 2.4M to 3.6M   |
| Mining                | 3   | 1.3M to 2.0M                | 3.9M to 6.0M   |
| Infra and ops         | 3   | 1.0M to 1.5M                | 3.0M to 4.5M   |

Total (no leader): 16.2M to 24.3M RMB, typical target 20M to 22M.

Leader compensation (top quant, first-tier):

- Total comp: 3.0M to 5.0M RMB (base + bonus + benefits).
- If trading is strong or role is business-critical, the upper band applies.

12 people (no leader) baseline:

- Total comp: 13.0M to 18.0M RMB.
- Typical target: 15M to 16M RMB with balanced seniority.

## Next Steps

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Quant Blueprint (Centralized,
  Non-Colo)](../16_QUANT_PLATFORM_BLUEPRINT.md)

> **Goal**: Turn the blueprint into an execution plan.

Immediate (0-30 days):

- Finalize dataset catalog (200 -> 1000 plan) and ownership.
- Lock L1 schemas and patch semantics; create hot path dashboards.
- Establish PIT merge templates and backfill playbooks.

Near-term (30-90 days):

- Launch L1 hot path with minute v0 + patch.
- Connect core L2 intraday enrich sources.
- Roll out governance profiles (base -> governance) by tier.

Quarter (90-180 days):

- Expand to 1000 dataset scale with automated data map.
- Harden multi-tenant access control and audit.
- Publish stable APIs and memmap exports for research.
