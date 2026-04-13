# Data Platform - Architecture and Contracts

- **Index**: [Data Platform Guide](README.md)
- **Back**: [Guides Index](../README.md)
- **Spec/Plan/Runner**: [Data Platform - Spec/Plan/Runner Architecture](spec-plan-runner.md)
- **Status**: Active
- **Last Updated**: 2026-03-31
- **Reference map**: [Data Platform Overview](README.md#data-platform---overview)
- **Purpose**: Architecture boundary, extensibility, and contract detail extracted from the guide index.

______________________________________________________________________

## Platform Architecture - Overview

> **Goal**: Show the platform boundary and runtime dependencies.

Key takeaways:

- Specs and policies live in the platform layer.
- Execution lives in orchestrators and runtime systems.
- Governance surfaces through adapters, not core.

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
graph LR
 subgraph U["Users"]
 direction LR
 A["Analyst"]
 D["Developer"]
 end

 subgraph P["Platform"]
 direction LR
 S["Script Registry"]
 DSL["Pipeline DSL"]
 POL["Policy Meta"]
 AD["Adapters"]
 end

 subgraph R["Runtime"]
 direction LR
 OR["Orchestrators"]
 CP["Compute"]
 IO["IO Storage"]
 end

 subgraph G["Governance"]
 direction LR
 GOV["Access Control"]
 CAT["Catalog Lineage"]
 OBS["Observability"]
 end

 A --> S
 D --> DSL
 DSL --> AD
 POL --> AD
 S --> AD
 AD --> OR
 OR --> CP
 OR --> IO
 AD --> GOV
 AD --> CAT
 AD --> OBS

 classDef layer1 fill:#fafafa,stroke:#424242,stroke-width:2px,color:#212121
 classDef layer2 fill:#f5f5f5,stroke:#616161,stroke-width:2px,color:#212121
 classDef layer3 fill:#eeeeee,stroke:#757575,stroke-width:2px,color:#212121
 class A,D layer3
 class S,DSL,POL,AD layer1
 class OR,CP,IO,GOV,CAT,OBS layer2
```

Notes:

- The platform defines specs and policies.
- Runtime systems execute and store data.
- Adapters bridge both.

______________________________________________________________________

## Architecture Overview

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform Overview](#data-platform---overview)

Key takeaways:

- Application code builds specs; adapters export them.
- Core execution stays inside Injector/AsyncInjector.
- Orchestrators own scheduling and runtime.

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
graph LR
 subgraph App["App Layer"]
 direction LR
 DSL["Pipeline DSL"]
 Steps["Step Functions"]
 end

 subgraph Ext["Extensions"]
 direction LR
 Spec["Pipeline Spec"]
 Adapter["Orch Adapter"]
 end

 subgraph Core["Core"]
 direction LR
 Comp["Computation"]
 Inj["Injector/Async"]
 end

 subgraph Orch["Orchestrators"]
 direction LR
 AF["Airflow DAG"]
 DG["Dagster Job Assets"]
 PF["Prefect Flow"]
 DS["DolphinScheduler"]
 end

 DSL --> Spec
 Steps --> Spec
 Spec --> Adapter
 Spec --> Comp
 Comp --> Inj
 Adapter --> AF
 Adapter --> DG
 Adapter --> PF
 Adapter --> DS

 classDef layer1 fill:#fafafa,stroke:#424242,stroke-width:2px,color:#212121
 classDef layer2 fill:#f5f5f5,stroke:#616161,stroke-width:2px,color:#212121
 classDef layer3 fill:#eeeeee,stroke:#757575,stroke-width:2px,color:#212121
 class DSL,Steps layer3
 class Spec,Adapter,AF,DG,PF,DS layer2
 class Comp,Inj layer1
```

______________________________________________________________________

## Extensibility Contract

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform Overview](#data-platform---overview)

> **Goal**: Enable infinite integrations without changing core semantics.

Key takeaways:

- Core stays stable; extensions carry change.
- Optional dependencies live outside the core.
- Metadata schemas evolve with backward-compatible defaults.

Rules:

- New integrations live in extensions or adapters, not core.
- Core APIs remain stable; extensions are additive and versioned.
- Metadata schemas evolve with backward-compatible defaults.
- Optional dependencies load at extension boundaries.

______________________________________________________________________

## Resolved Questions - Logic

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform Overview](#data-platform---overview)

> **Goal**: Provide clear decisions based on constraints and first principles.

Key takeaways:

- Decisions align with core constraints.
- Each choice has an explicit rationale.

| Question                  | Decision                                                                                                                          | Rationale                                         |
| ------------------------- | --------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------- |
| Streaming/micro-batch     | use `PipelineSpec.mode` + `partition.*`/`checkpoint.*` (no core types)                                                            | preserve core purity, map to native orchestrators |
| Minimal runtime context   | `run_id`, `task_id`, `schedule_time`, `attempt`, `upstream_tasks`                                                                 | smallest set for trace/retry/lineage              |
| Minimal checkpoint schema | `checkpoint.key`, `checkpoint.store.type`, `checkpoint.store.uri`, `checkpoint.interval`                                          | replay/offsets without storage coupling           |
| Schema compatibility      | `schema.name`, `schema.version`, `schema.compatibility`, `schema.format`, `schema.registry`                                       | decouple registry, keep contracts auditable       |
| Default quality/backfill  | `quality.profile=standard`; require `backfill.window` or `backfill.event_window` + idempotent sinks                               | safety without early strictness                   |
| Parallel fan-out          | control via `resource.concurrency` or orchestrator pools                                                                          | prevent hidden contention                         |
| PII governance            | governance is extension; require `governance.classification` + `governance.redact_keys`                                           | policy enforcement external, metadata auditable   |
| SQL extraction            | `.sql` + `sql_step`/`extract_step` with `resource.uri` + optional `sql.dialect`; DI provides `SqlExecutor`; sinks via IO managers | analyst logic separated from credentials/policy   |
| DolphinDB ELT             | `.dos` + `dolphindb_step` with `resource.uri`; no DF materialization by default                                                   | in-db compute with lineage                        |
| Minimal app-layer ETL     | DSL sugar + metadata; providers/adapters own connectors/quality/lineage/orchestration                                             | code-as-config stays small                        |

Notes:

- `checkpoint.store.type=redis` is protocol-based; Redis-compatible engines (for example, Dragonfly)
  are valid drop-in options.

______________________________________________________________________

## Data Platform - Overview

- **Last Updated**: 2026-03-01
- **Scope**: di-effect-core extensions (data platform DSL + orchestration adapters)
- **Status**: Active
- **Maturity**: Draft (design-ready)
- **Reference map**: This document

> **Thesis**: A policy-first data platform DSL built on a stable DI-Effect kernel, with adapters
> that enable broad integration.
>
> **SSOT**:
>
> - ADR-034 defines PipelineSpec/StepSpec and metadata schema.
> - ADR-035 defines adapter contracts and parity rules.
> - This guide mirrors those decisions for human readers.
>
> **App-layer minimization SSOT**:
>
> - [Application-Layer Minimization Patterns - SSOT](../usage/enterprise-positioning.md#application-layer-minimization-patterns---ssot)
>   (patterns).
> - [Core Code Examples - Application Patterns](../usage/application-patterns.md) (examples).
>
> **Metadata keys**:
>
> - SSOT: [packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.toml](../../../packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.toml) (policy registry).
> - Policy DSL - Metadata Keys in
>   [Policy DSL - Metadata Keys](appendix.md#policy-dsl---metadata-keys)
>   is the documentation mirror.
> - CI enforces policy registry lint in strict mode; runtime warns and preserves unknown keys.
> - Governance-sensitive deployments should include `audit.sink` and `ownership.team`
>   (`ownership.contact` recommended).
> - Enable the governance validation profile; otherwise default to base.
>
> **Execution protocol**:
>
> - Spec/Plan/Runner architecture and 00_04 coverage live in
>   [Data Platform - Spec/Plan/Runner Architecture](spec-plan-runner.md).

- **Index**: [Data Platform Guide](README.md)
- **Back**: [Data Platform Guide](README.md)
- **Spec/Plan/Runner**: [Data Platform - Spec/Plan/Runner Architecture](spec-plan-runner.md)

______________________________________________________________________

## Section Index

This document is split into focused sections:

- [Contents](data-platform-overview.md#overview-contents)
- [Goals and Non-Goals](data-platform-overview.md#goals-and-non-goals)
- [Reader Paths - Fast Track](data-platform-overview.md#reader-paths---fast-track)
- [Terminology Alignment](data-platform-overview.md#terminology-alignment)
- [Runtime Semantics Alignment](data-platform-overview.md#runtime-semantics-alignment)
- [First Principles](data-platform-overview.md#first-principles)
- [Dao -> Fa -> Shu -> Yong Map](data-platform-overview.md#dao---fa---shu---yong-map)
- [Foundations and Constraints](data-platform-overview.md#foundations-and-constraints)
- [Optimal Balance - Under Constraints](data-platform-overview.md#optimal-balance---under-constraints)
- [Integration Strategy](data-platform-overview.md#integration-strategy)
- [Data Platform Positioning](data-platform-overview.md#data-platform-positioning)
- [Cross-Scenario Convergence (Dao -> Fa -> Shu ->
  Yong)](data-platform-overview.md#cross-scenario-convergence-dao---fa---shu---yong)
- [Unified Substrate (Shared Contracts)](data-platform-overview.md#unified-substrate-shared-contracts)
- [Ultimate Form - End-State Architecture](data-platform-overview.md#ultimate-form---end-state-architecture)
- [Evolution Path - From Data Platform to Multi-Scenario
  Fabric](data-platform-overview.md#evolution-path---from-data-platform-to-multi-scenario-fabric)
- [Execution Roadmap - Quant Platform (Batch First, PIT
  Required)](data-platform-overview.md#execution-roadmap---quant-platform-batch-first-pit-required)
- [BI and Consumption](data-platform-overview.md#bi-and-consumption)
- [Capability Coverage (Minimum)](data-platform-overview.md#capability-coverage-minimum)
- [Capability Map (Full)](data-platform-overview.md#capability-map-full)
- [Platform Architecture - Overview](#platform-architecture---overview)
- [Architecture Overview](#architecture-overview)
- [Extensibility Contract](#extensibility-contract)
- [Resolved Questions - Logic](#resolved-questions---logic)

For cross-links and navigation, use the section index above.
