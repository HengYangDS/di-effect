# Data Platform Guide

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform Overview](#data-platform---overview)

This directory is the canonical, ordered Data Platform guide.

Each numbered document is the current SSOT entry point for one capability domain. Keep related
domains adjacent in numeric order so the reader can move from contracts -> connectors -> PIT/CDC ->
governance -> operations without cross-jumping through the tree.

Large capability guides such as `connectors.md`, `operations.md`, and `pit-cdc.md` use same-named
section folders. Keep the parent Markdown file as the canonical entry point and stable anchor
surface.

---

## Index

- [Data Platform - Fast Read](#data-platform---fast-read) - one-page orientation
- [Data Platform - Overview](#data-platform---overview) - positioning, architecture, principles
- [Data Platform - DSL Core](dsl.md) - DSL contracts and minimal execution
- [Data Platform - Metadata Policy](metadata-policy.md) - metadata rules and validation order
- [Data Platform - Orchestration Adapters](adapters.md) - adapter contracts, parity, mapping
- [Data Platform - Connectors and IO](connectors.md) - connectors and IO (index)
- [Data Platform - PIT and CDC](pit-cdc.md) - PIT/CDC (index)

**Continued**:

- [Data Platform - Governance and Observability](governance-observability.md) - governance,
  audit, lineage,
  quality
- [Data Platform - Operations Runbook](operations.md) - operations runbook (index)
- [Data Platform - BI and Consumption](bi-consumption.md) - BI/semantic layer and consumption
- [Data Platform - Streaming and Real-time](streaming-realtime.md) - streaming and real-time
- [Data Platform - Feature Store and ML](feature-store-ml.md) - feature store and ML
- [Data Platform - Data APIs and Sharing](data-apis-sharing.md) - data APIs and sharing
- [Data Platform - Integration Recommendations](integration-recommendations.md) - integration
  recommendations
- [Data Platform - Spec/Plan/Runner Architecture](spec-plan-runner.md) - Spec/Plan/Runner
  architecture and SSOT coverage
- [Data Domain and Business Domain Modeling](domain-modeling.md) - data and business domain
  modeling (calendar,
  symbology, universe, PIT)
- [Reference Services (Calendar, Symbology, Universe)](reference-services.md) - reference
  services (calendar, symbology,
  universe, chains)
- [Data Platform - Quant Blueprint (Centralized, Non-Colo)](quant-platform-blueprint.md) - quant
  platform blueprint
  (centralized, non-colo)
- [Data Platform - IR Execution Architecture](ir-execution-architecture.md) - IR execution
  architecture and
  migration

**Continued**:

- [Data Platform - Appendix](appendix.md) - appendices and extended matrices

---

## Reference Scenario

Data platform is the reference scenario for the di-effect architecture. It exercises every layer
(spec -> compile -> plan -> run) and anchors the Dao -> Fa -> Shu -> Yong narrative in a concrete,
auditable workflow. See [Data Platform - Overview](#data-platform---overview) for the map and
[Data Platform - Spec/Plan/Runner Architecture](spec-plan-runner.md) for the execution protocol.
The overview also
captures cross-scenario convergence and the evolution path from data platform baseline to ML/BI/AI
surfaces.

---

## Organization Rules (Minimal)

- Use a single numeric prefix for ordering (`01_`, `02_`, ...); avoid double prefixes.
- Avoid double numeric prefixes in file names (no `01_01_...` or `04_CONNECTORS/04_01_...`).
- Keep neighboring numbers reserved for neighboring capability domains; do not separate tightly
  coupled topics across distant files.
- Prefer one aggregate document per capability domain; split only when a child artifact has an
  independent lifecycle and a clear canonical parent.
- Update this index and reader paths whenever a new document is added.
- Keep cross-links relative and stable.

---

## Example Path Convention

- Use repo-relative local example paths under `var/data/examples/`.
- Do not use `/tmp`, drive-letter paths, or user-home absolute paths in active examples.
- Keep tool runtime state under `var/tools/`; reserve `var/tmp/` for non-canonical scratch only.

---

## Reader Paths

- **Fast read**: [Data Platform - Fast Read](#data-platform---fast-read) ->
  [Data Platform - Overview](#data-platform---overview) (reference map)
- **DSL author**: [Data Platform - Overview](#data-platform---overview) -> [Data Platform - DSL
  Core](dsl.md) ->
  [Data Platform - Metadata Policy](metadata-policy.md) ->
  [Data Platform - Connectors and IO - SQL and DolphinDB](connectors.md#data-platform---connectors-and-io---sql-and-dolphindb)
- **Adapter implementer**: [Data Platform - Overview](#data-platform---overview) ->
  [Data Platform - Orchestration Adapters](adapters.md) ->
  [Data Platform - Connectors and IO - Distributed Compute](connectors.md#data-platform---connectors-and-io---distributed-compute)
- **IR architect**: [Data Platform - Overview](#data-platform---overview) ->
  [Data Platform - Spec/Plan/Runner Architecture](spec-plan-runner.md) ->
  [Data Platform - IR Execution Architecture](ir-execution-architecture.md)
- **Platform owner**: [Data Platform - Overview](#data-platform---overview) ->
  [Data Platform - Governance and Observability](governance-observability.md) ->
  [Data Platform - Operations Runbook - Platform Baseline](operations.md#data-platform---operations-runbook---platform-baseline) ->
  [Data Platform - Operations Runbook - Reliability and
  Integration](operations.md#data-platform---operations-runbook---reliability-and-integration)
- **Quant research (A-share mid/low freq)**: [Data Platform - Overview](#data-platform---overview) ->
  [Data Platform - Connectors and IO - A-Share Mid/Low-Frequency Quant
  Scenario](connectors.md#data-platform---connectors-and-io---a-share-midlow-frequency-quant-scenario) ->
  [Data Platform - PIT and CDC - PIT for A-Share Fundamentals (Three
  Statements)](pit-cdc.md#data-platform---pit-and-cdc---pit-for-a-share-fundamentals-three-statements)
- **Ops/on-call**: [Data Platform - PIT and CDC - Operations and
  Recovery](pit-cdc.md#data-platform---pit-and-cdc---operations-and-recovery) ->
  [Data Platform - Operations Runbook - Performance and
  Backfill](operations.md#data-platform---operations-runbook---performance-and-backfill) ->
  [Data Platform - Operations Runbook - Operational
  Checklist](operations.md#data-platform---operations-runbook---operational-checklist)
- **BI/analytics**: [Data Platform - Overview](#data-platform---overview) ->
  [Data Platform - BI and Consumption](bi-consumption.md) ->
  [Data Platform - Governance and Observability](governance-observability.md)
- **Integrations**: [Data Platform - Integration Recommendations](integration-recommendations.md)
  ->
  [Data Platform - Governance and Observability](governance-observability.md)
- **Source resilience**:
  [Data Platform - Source Resilience Cheatsheet](connectors.md#data-platform---source-resilience-cheatsheet)
  -> [Data Platform - Operations Runbook - Reliability and
  Integration](operations.md#data-platform---operations-runbook---reliability-and-integration)
- **Incident response**:
  [Data Platform - Operations Runbook - Incident Template
  (Minimal)](operations.md#data-platform---operations-runbook---incident-template-minimal)
- **Domain modeling**: [Data Domain and Business Domain Modeling](domain-modeling.md) ->
  [Data Platform - PIT and CDC - Foundations](pit-cdc.md#data-platform---pit-and-cdc---foundations)
- **CSV options**: [CSV Options and Dialect Model](connectors.md#csv-options-and-dialect-model) ->
  [Data Platform - DSL Core](dsl.md)
- **Reference services**: [Reference Services (Calendar, Symbology,
  Universe)](reference-services.md) ->
  [Data Domain and Business Domain Modeling](domain-modeling.md)

Back: [Guides Index](../README.md)

---

## Data Platform - Fast Read

- **Index**: [Data Platform Guide](README.md)
- **Back**: [Data Platform Guide](README.md)
- **Spec/Plan/Runner**: [Data Platform - Spec/Plan/Runner Architecture](spec-plan-runner.md)
- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform Overview](#data-platform---overview)

---

## Contents

- [What this guide is](#what-this-guide-is)
- [Core idea in 6 lines](#core-idea-in-6-lines)
- [Minimal flow](#minimal-flow)
- [Cross-scenario substrate](#cross-scenario-substrate)
- [Priority roadmap (batch-first, PIT required)](#priority-roadmap-batch-first-pit-required)
- [Where to go next](#where-to-go-next)

---

## What this guide is

> **Goal**: Provide a one-page orientation without adding new rules.

Key takeaways:

- Core stays small; integrations live in adapters/extensions.
- Code-as-config is default; policy lives in metadata.
- Orchestrators schedule; Injector runs; adapters map.
- Data platform is the reference scenario for the full di-effect substrate.

---

## Core idea in 6 lines

1. Define pipeline structure in code (DSL).
1. Keep scripts in files; reference by id/path.
1. Attach policy metadata to steps and pipeline.
1. Export to orchestrators via adapters (deterministic).
1. Runtime context is normalized; Result semantics are preserved.
1. Governance + observability are metadata-driven and adapter-emitted.

---

## Minimal flow

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
  DSL["Pipeline DSL"] --> Export["Adapter export"] --> Orchestrator["Orchestrator"] --> Injector["Injector run"] --> Hooks["IO/Quality/Lineage"]
  classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
  class DSL,Export,Orchestrator,Injector,Hooks step
```

Minimum contracts:

- `inputs/outputs` define lineage.
- `release.version` pins pipeline releases; script registry hashes (`script.hash`) pin script
  artifacts.
- `resource.*` controls concurrency/resources.
- `quality.*` gates promotion.

Notes:

- Policy keys follow the policy registry SSOT; see [Data Platform - Metadata
  Policy](metadata-policy.md)
  and Policy DSL - Metadata Keys.
- Signals such as `quality.pass` are emitted by adapters, not metadata keys.

---

## Cross-scenario substrate

> **Goal**: Show the shared core for data, ML, research, BI, and AI.

Key takeaways:

- One runtime: Result/Effect/Computation stay unchanged.
- One policy plane: metadata keys and validation rules are shared.
- One adapter contract: exports preserve determinism and Result boundaries.

See [Data Platform - Overview](#data-platform---overview) for the full convergence map.

---

## Priority roadmap (batch-first, PIT required)

1. **Stage 0: Batch functional closure**: SQL/script ingestion, batch reads (RDBMS/MySQL primary,
   Redis/FTP/S3/OSS/files), DolphinDB sink, multi-sink fanout, CSV/Parquet/Arrow exports, minimal
   quality checks.
1. **Stage 1: CDC + PIT reliability**: CDC normalize + PIT merge (SCD2/zipper), idempotent merges,
   replay/backfill, data map snapshot, monitoring baseline (MySQL binlog/redo CDC first).
1. **Stage 2: Governance + consumption**: catalog/lineage, BI consumption, data map UI/search.
1. **Stage 3: Streaming extension**: Kafka/CDC streaming inputs and PIT parity.
1. **Stage 4: Compliance + cost**: RBAC/ABAC, redaction, audit retention, cost budgets.
1. **Stage 5: Feature store + ML readiness**: training snapshots, feature engineering, online
   feature publish, training dataset generation, quality checks.

Notes:

- PIT is non-negotiable when upstream overwrites data.
- Data map + monitoring are Stage 1 because replay depends on them.
- Redis connectors target the Redis protocol; Dragonfly is a drop-in option.

---

## Stage evidence (examples)

| Stage | Example(s)                                                                                                                                                                                                                                                           | Notes                                                               |
| ----- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------- |
| 0     | `examples/data_ingestion/rdbms_connector.py`, `examples/data_fusion/multi_sink.py`, `examples/data_ingestion/hybrid_storage.py`, `examples/data_ingestion/object_store.py`, `examples/data_ingestion/redis_snapshot.py`, `examples/data_ingestion/memmap_storage.py` | Batch ETL + multi-sink + object store + redis snapshot + memmap IO  |
| 1     | `examples/cdc_and_pit/cdc_to_pit.py`, `examples/cdc_and_pit/binlog_realtime.py`, `examples/advanced_production/monitoring.py`                                                                                                                                        | CDC/PIT + monitoring + data map                                     |
| 2     | `examples/advanced_production/governance.py`                                                                                                                                                                                                                         | Catalog + lineage + OpenLineage payload                             |
| 3     | `examples/advanced_production/streaming.py`                                                                                                                                                                                                                          | Streaming trigger + PIT parity (micro-batch)                        |
| 4     | `examples/advanced_production/compliance.py`                                                                                                                                                                                                                         | RBAC/ABAC + redaction + cost guardrails                             |
| 5     | `examples/advanced_production/feature_store.py`                                                                                                                                                                                                                      | Training snapshot -> features -> online publish -> training dataset |

---

## Evidence bundle (execution)

- Batch runner: RUN-21 in [Runbook Registry](../reference/runbook-registry.md)
- Smoke tests: `tests/integration/data_platform/test_data_platform_examples.py` (stage0-5 + CDC/PIT
  \+ binlog)
- Optional E2E: `examples/quant_scenarios/daily_factor_pipeline.py` +
  `tests/e2e/data_platform/test_quant_daily_e2e.py::test_quant_daily_e2e_example`
- Local run evidence (examples + e2e snapshot):
  `var/evidence/run_20260209_daily_snapshot_v6/examples/data-platform-examples.log`
- Snapshot evidence (policy + golden path + examples/e2e):
  `var/evidence/run_20260209_daily_snapshot_v6/daily-snapshot.log`

---

## Where to go next

- Start with [Data Platform - Overview](#data-platform---overview) for principles and architecture.
- Go to [Data Platform - DSL Core](dsl.md) for the DSL contract.
- Use [Data Platform - Orchestration Adapters](adapters.md) for adapter parity.
- See [Data Platform - Metadata Policy](metadata-policy.md) for registry/lint order.
- Refer to [Data Platform - Governance and Observability](governance-observability.md) for
  governance and
  lineage.
- Use [Data Platform - PIT and CDC - Operations and
  Recovery](pit-cdc.md#data-platform---pit-and-cdc---operations-and-recovery) for PIT
  recovery.
- For BI consumption and semantic models, use [Data Platform - BI and
  Consumption](bi-consumption.md).

**Continued**:

- For streaming, ML features, APIs, and integration choices, see
  [Data Platform - Streaming and Real-time](streaming-realtime.md),
  [Data Platform - Feature Store and ML](feature-store-ml.md),
  [Data Platform - Data APIs and Sharing](data-apis-sharing.md), and
  [Data Platform - Integration Recommendations](integration-recommendations.md).

---

## Overview Contents

- **Status**: Active

- **Last Updated**: 2026-03-01

- **Reference map**: [Data Platform Overview](#data-platform---overview)

- [Goals and Non-Goals](#goals-and-non-goals)

- [Reader Paths - Fast Track](#reader-paths---fast-track)

- [Terminology Alignment](#terminology-alignment)

- [Runtime Semantics Alignment](#runtime-semantics-alignment)

- [First Principles](#first-principles)

- [Dao -> Fa -> Shu -> Yong Map](#dao---fa---shu---yong-map)

- [Foundations and Constraints](#foundations-and-constraints)

- [Optimal Balance - Under Constraints](#optimal-balance---under-constraints)

**Continued**:

- [Integration Strategy](#integration-strategy)
- [Data Platform Positioning](#data-platform-positioning)
- [Platform Essentials (MECE)](#platform-essentials-mece)
- [Cross-Scenario Convergence (Dao -> Fa -> Shu ->
  Yong)](#cross-scenario-convergence-dao---fa---shu---yong)
- [Unified Substrate (Shared Contracts)](#unified-substrate-shared-contracts)
- [Ultimate Form - End-State Architecture](#ultimate-form---end-state-architecture)
- [Evolution Path - From Data Platform to Multi-Scenario
  Fabric](#evolution-path---from-data-platform-to-multi-scenario-fabric)
- [Execution Roadmap - Quant Platform (Batch First, PIT
  Required)](#execution-roadmap---quant-platform-batch-first-pit-required)
- [BI and Consumption](#bi-and-consumption)
- [Capability Coverage (Minimum)](#capability-coverage-minimum)
- [Capability Map (Full)](#capability-map-full)
- [Platform Architecture - Overview](#platform-architecture---overview)

**Continued**:

- [Architecture Overview](#architecture-overview)
- [Extensibility Contract](#extensibility-contract)
- [Resolved Questions - Logic](#resolved-questions---logic)

---

## Goals and Non-Goals

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform Overview](#data-platform---overview)

| Type      | Items                                                                                                                                                                                                                                     |
| --------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Goals     | Deliver an enterprise data platform DSL with minimal app code; preserve core semantics and stability; integrate broadly via adapters; enforce governance, observability, and auditability; keep Python 3.6-3.13 and reuse mature packages |
| Non-goals | No semantic changes to core Effect/Result/Computation/Injector; no vendor runtime in core; no custom config language in core; no implicit async or parallelism in sync path; no replacement of external orchestrators or storage engines  |

---

## Reader Paths - Fast Track

- **Status**: Active

- **Last Updated**: 2026-03-01

- **Reference map**: [Data Platform Overview](#data-platform---overview)

- **Adapter implementer**: ADR-035 Decision + Contract Clarifications. Guide sections: Local Run

  Parity, Runtime Context Normalization, Policy Conflict Resolution, Adapter Template.

- **DSL author**: ADR-034 Decision + Contract Clarifications; guide sections on Minimal DSL
  Template, Step Rules, and Policy Conflict Resolution.

- **Platform owner**: guide sections on CI gates, promotion gates, governance, and acceptance
  checklists; ADR-020 for extension boundaries.

- **Reviewer**: ADR-034/035 acceptance gates + guide acceptance checklist; verify determinism,
  parity, and runtime semantics alignment.

Reader guide convention: Use the "Reader guide" line as a quick hint. Unless noted, validation
follows the policy registry.

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
graph LR
subgraph Roles["Roles"]
 direction LR
 R1["Adapter owner"]
 R2["DSL author"]
 R3["Platform owner"]
 R4["Reviewer"]
end

 R1 --> A1["ADR-035"]
 R1 --> A2["Local Run Parity"]
 R1 --> A3["Context Normalize"]
 R1 --> A4["Adapter Template"]

 R2 --> B1["ADR-034"]
 R2 --> B2["Minimal DSL"]
 R2 --> B3["Step Rules"]
 R2 --> B4["Policy Conflict"]

 R3 --> C1["CI+Promotion"]
 R3 --> C2["Governance"]
 R3 --> C3["Acceptance"]

 R4 --> D1["ADR-034/035 Gates"]
 R4 --> D2["Determinism+Parity"]
 R4 --> D3["Runtime Alignment"]
```

---

## Terminology Alignment

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform Overview](#data-platform---overview)

| Term                          | Meaning                                                                | Used in                        |
| ----------------------------- | ---------------------------------------------------------------------- | ------------------------------ |
| Spec determinism              | PipelineSpec build/compile yields stable step/edge order               | ADR-034, determinism tests     |
| Deterministic export ordering | Adapter exports are stable and ordered with deterministic tie-breakers | ADR-035, export ordering tests |
| Local parity                  | Local Injector run behavior matches adapter export semantics           | Guide parity matrix            |
| Adapter parity                | Cross-orchestrator exports preserve the same semantics                 | ADR-035 parity tests           |
| Validation profile            | Named policy profile (base/governance) applied in CI                   | ADR-034/035                    |
| Strict validation             | CI mode: invalid metadata -> error; runtime warns                      | ADR-034/035                    |
| Runtime context               | Normalized run_id/task_id/schedule_time/attempt/upstream_tasks         | ADR-035, adapter guidance      |
| Export artifact               | Orchestrator-neutral export summary for tests and audit                | ADR-035                        |

---

## Runtime Semantics Alignment

- **Status**: Active

- **Last Updated**: 2026-03-01

- **Reference map**: [Data Platform Overview](#data-platform---overview)

- Result carries business failures; exceptions carry platform failures (ADR-023/ADR-028).

- Computation is a policy wrapper and delegates execution to Injector; adapters never execute
  business logic.

- Dependency resolution happens inside step execution (Injector/AsyncInjector), not in orchestrator
  DAG construction.

- Adapters must preserve Result/exception boundaries and must not reclassify errors.

- Hooks emit data-only payloads; logging/exporters remain outside core (ADR-011/ADR-027).

---

## First Principles

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform Overview](#data-platform---overview)

1. The core is small, stable, and deterministic. Everything else is an extension.
1. Boundaries are explicit. Business errors live in Result; platform errors are exceptions.
1. Code-as-config is the default. Metadata is typed and validated.
1. Separation of concerns is enforced. Scripts, orchestration, and runtime policy stay independent.
1. Integrations are adapters. Optional dependencies never pollute the core.
1. Observability and governance are first-class, not afterthoughts.

---

## Dao -> Fa -> Shu -> Yong Map

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform Overview](#data-platform---overview)

> **Goal**: Bind first principles to the data platform reference scenario.

Dao (invariants):

- Single runtime truth: Result/Effect/Computation is the only execution engine.
- Deterministic compile: spec -> graph -> plan is stable and repeatable.
- Explicit boundaries: dependencies, scopes, and policies are declared, not inferred.
- Observability contract: hooks/events emit structured data, not log text.
- No shadow models: DSL/adapters never introduce parallel semantics.

Fa (runtime contracts):

- Effect runtime: Result/Effect/Computation define execution semantics.
- DI graph: DepKey + DependencyGraph define wiring and lifecycle boundaries.
- Scope + policy: runtime context and enforcement live in core.
- Event envelope: uniform schema for observability and audit.

Shu (composition tools):

- Spec layer: PipelineSpec/StepSpec + MetadataPolicy are the platform model.
- Plan layer: spec compilation + plan runner are the execution bridge.
- Adapter layer: db/stream/cloud/orchestration connectors remain external.
- Utility layer: compat + stdlib enable safe, ergonomic composition.

Yong (data platform solutions):

- Ingestion + PIT/CDC + backfill as spec-driven pipelines.
- Quality, governance, and lineage as metadata-backed gates.
- Serving exports and BI handoff as adapter-owned workflows.

Common substrate across scenarios:

- ML, strategy research, BI, and AI reuse the same spec/plan/runtime substrate.
- Data platform is the reference scenario because it exercises every layer.
- See [Full Picture and Progress Control](../../planning/ecosystem/eco-004-full-picture-progress.md) for
  the
  full map.

---

## Foundations and Constraints

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform Overview](#data-platform---overview)

Principles:

- Purity: Effect/Result semantics remain unchanged.
- Explicit boundaries: business errors live in Result; platform errors are exceptions.
- Determinism: the same spec produces the same graph order.
- Minimal surface: a small DSL with code-as-config defaults.
- Extensibility: metadata lives on Computation; adapters sit outside core.

Foundations:

- Result is a sum type.
- Effect composes explicit ctx + Result.
- Computation is a policy wrapper that holds metadata and delegates execution to Injector.

Constraints:

- Python 3.6-3.13 with TypeVar registry (ADR-009).
- Optional adapters keep core dependency-robust (ADR-020).
- Config is external and typed (ADR-021).
- Observability returns data; no printing (ADR-011).
- Async is opt-in; sync remains deterministic (ADR-010/014).

---

## Optimal Balance - Under Constraints

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform Overview](#data-platform---overview)

| Tension                         | Decision                                          | Rationale                              |
| ------------------------------- | ------------------------------------------------- | -------------------------------------- |
| Core stability vs features      | Keep core minimal; add integrations in extensions | Stable kernel and long-term evolution  |
| DSL brevity vs clarity          | Small builder, explicit names                     | Readable and audit-friendly            |
| Type safety vs flexibility      | Typed config + DI overrides                       | Safe defaults with escape hatches      |
| Performance vs abstraction      | Compiled plans + caching                          | Low overhead and predictable latency   |
| Integration breadth vs coupling | Adapter per domain                                | Decoupled upgrades and minimal lock-in |
| Governance vs velocity          | Policy metadata + gated promotion                 | Compliance without blocking iteration  |

---

## Integration Strategy

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform Overview](#data-platform---overview)

Goal: integrate broadly without coupling core to vendor runtimes.

Key takeaways:

- Core stays untouched; adapters absorb vendor change.
- Integration is layered: providers, adapters, IO managers, hooks.
- Metadata is the contract that keeps integrations coherent.
- Data platform remains the reference scenario for the shared substrate.

---

## Integration Surface Matrix

| Domain              | Examples                                                                                           | Integration Surface             | Notes                       |
| ------------------- | -------------------------------------------------------------------------------------------------- | ------------------------------- | --------------------------- |
| DataFrame/Arrow     | Pandas, Polars, PyArrow                                                                            | Step functions + IO managers    | Use datasets for lineage    |
| Distributed compute | Dask, Ray                                                                                          | Step adapters or remote runners | Keep Result boundary        |
| Orchestration       | Dagster, Airflow, Prefect, DolphinScheduler                                                        | OrchestrationAdapter            | Normalize runtime context   |
| Databases           | PostgreSQL, MySQL, MSSQL, DolphinDB, Redis (protocol-compatible engines such as Dragonfly), DuckDB | DI providers for clients        | Pooling via config          |
| Messaging           | Kafka, RabbitMQ                                                                                    | Source/sink steps + DI          | Ack policy at step boundary |
| ML/AI               | PyTorch                                                                                            | Training steps + artifacts      | Keep payloads small         |
| Quality             | Great Expectations, Soda, Pandera                                                                  | Quality adapters                | Fail or warn                |
| Catalog/Lineage     | DataHub, OpenMetadata, OpenLineage                                                                 | Catalog adapters                | Publish metadata            |
| Schema              | Pandera, PyArrow                                                                                   | Schema adapters                 | Versioned contracts         |
| Governance          | RBAC, PII redaction                                                                                | Governance adapters             | Policy enforcement          |

### Integration Patterns

Patterns:

- Providers for external clients (db/cache/queue).
- Step adapters for compute backends (Dask/Ray).
- Dataset IO managers for storage and lineage.
- Orchestrator adapters for scheduling and context binding.
- Hooks for metrics, tracing, and audit events.
- Quality adapters for validation and gating.
- Catalog adapters for data map registration.

**Continued**:

- Schema adapters for versioning and compatibility.
- Governance adapters for access control and redaction.

---

## Data Platform Positioning

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform Overview](#data-platform---overview)

> **Goal**: Define the platform boundary, services, and operating model.

Key takeaways:

- The kernel stays thin; adapters carry integration complexity.
- Policy is centralized; execution is delegated.
- Services are optional and replaceable, not hard dependencies.
- BI/semantic layers are treated as consumption services, integrated via adapters.

Platform scope and boundary:

- The kernel stays thin: DI-Effect core + policy-driven pipeline DSL.
- Adapters provide orchestration, governance, observability, and compute integration.
- Scheduling, storage, and compute remain delegated to existing systems.

---

## Platform Service Map

| Layer         | Service        | Responsibility                    | Extension                                          |
| ------------- | -------------- | --------------------------------- | -------------------------------------------------- |
| Ingestion     | connectors     | RDBMS, file, ftp, s3/oss, api     | `di-effect-db`, `di-effect-cloud`, `di-effect-api` |
| Transform     | SQL/DolphinDB  | `.sql`/`.dos` execution           | `di-effect-db`                                     |
| Compute       | distributed    | Dask/Ray execution                | `di-effect-distributed`                            |
| Orchestration | adapters       | Airflow/Dagster/Prefect/DS        | `di-effect-orchestration`                          |
| Quality       | validation     | Great Expectations, Soda, Pandera | `di-effect-governance`                             |
| Catalog       | metadata       | DataHub, OpenMetadata             | `di-effect-governance`                             |
| Lineage       | graph export   | OpenLineage                       | `di-effect-governance`                             |
| Observability | metrics/traces | hooks + OTel                      | `di-effect-observability`                          |
| Governance    | policies       | RBAC/ABAC, redaction              | `di-effect-governance`                             |

Notes:

- The core stays vendor-agnostic.
- Services are optional, versioned, and replaceable.

### Platform Capabilities - North Star

| Capability     | Outcome           | Contract                    |
| -------------- | ----------------- | --------------------------- |
| Code-as-config | minimal app code  | DSL + metadata              |
| Determinism    | reproducible runs | `release.version` + hashes  |
| Quality        | explicit checks   | `quality.*`                 |
| Lineage        | dataset graph     | `inputs/outputs`            |
| Compliance     | auditability      | `governance.*` + audit logs |
| Interop        | pluggable stacks  | adapter contracts           |

### Platform Essentials (MECE)

> **Goal**: Provide a minimal, complete platform concern map without deep design.

Key takeaways:

- Each concern has a single home and clear boundary.
- Keep policy in metadata; keep execution in adapters and runtimes.

| Domain                  | Core question                          | Boundary                               |
| ----------------------- | -------------------------------------- | -------------------------------------- |
| Ingestion and IO        | how data enters the platform           | connectors/adapters                    |
| Storage and serving     | where data lands and is queried        | external engines/systems               |
| BI and consumption      | how data is modeled and used           | semantic layer + BI adapters           |
| Compute/orchestration   | how work is scheduled and run          | orchestrators + runtime                |
| Metadata and lineage    | how data is discovered and traced      | catalog/lineage adapters               |
| Quality and reliability | whether data is correct and replayable | checks + PIT/CDC + backfill            |
| Security and governance | who can access and what is visible     | RBAC/ABAC + redaction                  |
| Observability and ops   | how runs are monitored and audited     | hooks + audit sinks                    |
| Lifecycle and cost      | retention and spend control            | lifecycle policies + finops            |
| Developer experience    | how fast teams can build safely        | DSL + templates + CI gates             |
| Environment promotion   | how changes reach prod safely          | dev/test/prod gates + release/rollback |

---

## Cross-Scenario Convergence (Dao -> Fa -> Shu -> Yong)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform Overview](#data-platform---overview)

> **Goal**: Expand the Dao -> Fa -> Shu -> Yong map across data platform, ML, research, BI, and AI.

Key takeaways:

- Each scenario is a different "Yong" surface anchored to the same Dao/Fa/Shu substrate.
- Data platform remains the reference because it touches every boundary (PIT/CDC, governance, and
  orchestration).
- ML, strategy research, BI, and AI are additive layers, not divergent runtimes.

---

## Scenario Map (Condensed)

**Data platform (reference)**:

- Dao: deterministic spec -> plan; PIT correctness; explicit policy metadata.
- Fa: PipelineSpec + MetadataPolicy + AdapterContext.
- Shu: connectors, PIT/CDC adapters, plan runner, orchestration export.
- Yong: ingestion, backfill, serving exports, governance audit.

**ML platform**:

- Dao: reproducibility, dataset identity, feature lineage, model governance.
- Fa: dataset/feature metadata keys (`feature.*`, `training.*`, `model.*`).
- Shu: feature store adapters, training runners, evaluation exporters.
- Yong: training pipelines, model registry, online/offline feature sync.

**Strategy research (quant)**:

- Dao: point-in-time correctness, deterministic backtests, explicit data scopes.
- Fa: universe/signal/policy metadata (`universe.*`, `signal.*`, `backtest.*`).
- Shu: PIT/CDC pipelines + backtest runners + dataset snapshots.
- Yong: daily research runs, portfolio simulations, strategy promotion gates.

**BI/analytics**:

- Dao: semantic layer decoupled from runtime; dataset contracts are stable.
- Fa: dataset + metric definitions (`dataset.*`, `bi.*`, `metric.*`).
- Shu: BI adapters, dataset exports, caching and semantic models.
- Yong: dashboards, self-serve analysis, controlled data sharing.

**AI integration**:

- Dao: auditable prompts and data access; policy-enforced retrieval.
- Fa: retrieval metadata (`rag.*`, `prompt.*`, `guardrail.*`, `audit.*`).
- Shu: vector store adapters, LLM clients, MCP integrations.
- Yong: RAG workflows, policy-gated copilots, audit-ready traces.

---

## Unified Substrate (Shared Contracts)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform Overview](#data-platform---overview)

> **Goal**: Re-state the common base after scenario expansion.

Shared contracts (SSOT):

- **Spec/Plan**: PipelineSpec/StepSpec and compiled plan order remain deterministic.
- **Metadata**: policy registry keys are the single policy surface for all scenarios.
- **Runtime context**: run_id/task_id/schedule_time/attempt/upstream_tasks are universal.
- **Event envelope**: hooks emit structured data, not logs or side effects.
- **Dataset identity**: stable dataset naming + versioning anchors lineage and audit.
- **Adapter parity**: local run semantics match orchestration exports.

---

## Ultimate Form - End-State Architecture

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform Overview](#data-platform---overview)

> **Goal**: Describe the target architecture in a single, unified statement.

End-state intent:

- A **policy-first data fabric** where all scenarios are expressed as specs.
- A **single execution kernel** (DI-Effect core) with many adapters, not many runtimes.
- A **unified metadata plane** that drives governance, lineage, and quality.
- A **self-serve surface** where teams add capabilities by authoring specs and metadata.
- A **composable integration layer** where connectors and adapters can be swapped without semantic
  drift.

Operational characteristics:

- Deterministic replay and PIT are guaranteed for all production datasets.
- Governance and audit are enforced by metadata, not ad-hoc code.
- Observability is data-first (events, lineage, quality signals).
- Release and promotion gates are policy-driven and automated.

---

## Evolution Path - From Data Platform to Multi-Scenario Fabric

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform Overview](#data-platform---overview)

> **Goal**: Show how the platform evolves without rewriting the kernel.

Phases (top-down):

1. **Kernel stabilization**: DI-Effect core + policy registry are stable and audited.
1. **Data platform baseline**: ingestion + PIT/CDC + quality + deterministic export.
1. **Governance hardening**: lineage, catalog, and audit sink in strict mode.
1. **Scenario expansion**: ML, BI, AI, and research layers adopt the same spec + policy contracts.
1. **Fabric convergence**: cross-domain workflows (features -> strategies -> BI) share lineage and
   policy gates.

Notes:

- This is additive: each phase builds on the previous without changing core semantics.
- The quant platform roadmap below is the concrete instantiation of phase 2+.

---

## Execution Roadmap - Quant Platform (Batch First, PIT Required)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform Overview](#data-platform---overview)

> **Goal**: Provide a strict priority plan for minute-frequency quant workloads with PIT as a hard
> constraint.

Key takeaways:

- Batch is the primary lane; streaming is added after PIT/CDC stability.
- CDC + PIT (SCD2/zipper tables) are mandatory when upstream overwrites data.
- Data map and monitoring are Stage 1 items because replay/backfill depends on them.

Primary data path:

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
  Sources["Sources"] --> Landing["Landing + CDC"] --> PIT["PIT (DolphinDB)"] --> Curated["Curated/Serving"] --> Downstream["Downstream"]
  classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
  class Sources,Landing,PIT,Curated,Downstream step
```

Legend: Sources = RDBMS/Redis/Kafka/FTP/S3/OSS/files. Downstream = BI/API/files.

---

## Stage Priorities

| Stage | Focus                             | Scope (what must exist)                                                                                                                                                                                                                                                                     | Exit Criteria                                                                                                     |
| ----- | --------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------- |
| 0     | Batch functional closure          | SQL/script registry + hashes; RDBMS (MySQL primary) + file/FTP/S3/OSS batch reads; Redis batch snapshots; schema checkpoint (minimal); DolphinDB sink; multi-sink fanout; CSV/Parquet/Arrow export; minimal quality checks (row_count/schema/drift)                                         | End-to-end batch ETL runs from source to DolphinDB + file sinks and is reproducible                               |
| 1     | CDC + PIT reliability             | CDC normalization (op/source_ts/source_seq/hash); checkpoints/watermarks; PIT merge (SCD2/zipper); idempotent merges; replay/backfill; multi-source fusion + reconciliation; data map snapshot; monitoring baseline (CDC lag, PIT merge latency, failure rate) with MySQL binlog/redo first | As-of queries correct; overwrite sources retain history; CDC lag within SLA; replay produces consistent PIT state |
| 2     | Governance + consumption baseline | Catalog ingest + lineage export; data map UI/search; BI consumption from curated/serving; data API/sharing surfaces                                                                                                                                                                         | Datasets searchable; lineage visible; BI consumption stable; governance profile enforceable                       |
| 3     | Streaming extension               | Kafka/CDC streaming inputs; micro-batch parity with PIT; exactly-once/at-least-once strategy; streaming observability (watermark/backpressure)                                                                                                                                              | Streaming pipelines converge to the same PIT semantics as batch                                                   |
| 4     | Compliance + cost                 | RBAC/ABAC, redaction, audit retention, cost budgets                                                                                                                                                                                                                                         | Compliance auditable; cost/SLO governance enforced                                                                |
| 5     | Feature store + ML readiness      | Training snapshots + feature engineering; online feature publish; training dataset + labels; feature quality checks; catalog + lineage links                                                                                                                                                | Features published online; training datasets reproducible; quality checks pass                                    |

Notes:

- RDBMS CDC (binlog/redo) is staged into CDC normalize before PIT merge.
- Kafka is treated as a streaming carrier, not the PIT store; PIT remains DolphinDB.
- If business requires historical reconstruction, Stage 1 is non-negotiable.

### Stage Exit Criteria (Quick Scan)

- Stage 0: batch ETL runs end-to-end with reproducible outputs.
- Stage 1: PIT queries correct as-of; CDC lag within SLA; replay/backfill deterministic.
- Stage 2: datasets searchable; lineage visible; BI consumption stable.
- Stage 3: streaming parity with batch PIT; lag and watermark observability in place.
- Stage 4: compliance audits pass; cost guardrails enforced.
- Stage 5: feature store outputs published; training datasets reproducible; quality checks pass.

### Stage Evidence (Examples + Tests)

> **Goal**: Provide concrete proof that each stage has a runnable anchor.

| Stage | Evidence anchor (examples)                                                                                                                                                                                                                                           | Verification                                                                                        |
| ----- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------- |
| 0     | `examples/data_ingestion/rdbms_connector.py`, `examples/data_fusion/multi_sink.py`, `examples/data_ingestion/hybrid_storage.py`, `examples/data_ingestion/object_store.py`, `examples/data_ingestion/redis_snapshot.py`, `examples/data_ingestion/memmap_storage.py` | [RUN-21](../reference/runbook-registry.md)                                                          |
| 1     | `examples/cdc_and_pit/cdc_to_pit.py`, `examples/cdc_and_pit/binlog_realtime.py`, `examples/data_fusion/multi_source_pit.py`, `examples/advanced_production/monitoring.py`                                                                                            | `tests/integration/data_platform/test_data_platform_examples.py` (stage1 + CDC/PIT)                 |
| 2     | `examples/advanced_production/governance.py`                                                                                                                                                                                                                         | `tests/integration/data_platform/test_data_platform_examples.py::test_stage2_governance_example`    |
| 3     | `examples/advanced_production/streaming.py`                                                                                                                                                                                                                          | `tests/integration/data_platform/test_data_platform_examples.py::test_stage3_streaming_example`     |
| 4     | `examples/advanced_production/compliance.py`                                                                                                                                                                                                                         | `tests/integration/data_platform/test_data_platform_examples.py::test_stage4_compliance_example`    |
| 5     | `examples/advanced_production/feature_store.py`                                                                                                                                                                                                                      | `tests/integration/data_platform/test_data_platform_examples.py::test_stage5_feature_store_example` |

Local evidence artifact:
`var/evidence/run_20260209_daily_snapshot_v6/examples/data-platform-examples.log`

---

## BI and Consumption

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform Overview](#data-platform---overview)

> **Goal**: Make BI a first-class consumer without coupling the core to BI vendors.

Key takeaways:

- BI uses curated datasets and semantic layers, not core runtime changes.
- Semantic models live in external services and are integrated via adapters.
- Lineage, quality, and governance remain dataset-centric.

See [Data Platform - BI and Consumption](bi-consumption.md) for the full BI/semantic layer
contract.

---

## Capability Coverage (Minimum)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform Overview](#data-platform---overview)

> **Goal**: Confirm platform completeness without over-designing details.

| Capability                   | Where covered                                | Boundary |
| ---------------------------- | -------------------------------------------- | -------- |
| Ingestion and IO             | 04_CONNECTORS/                               | adapters |
| Orchestration + runtime      | dsl.md + adapters.md                         | adapters |
| PIT/CDC/backfill             | 05_PIT_CDC/ + 07_OPERATIONS/                 | adapters |
| Governance/lineage/quality   | governance-observability.md + appendix.md    | policy   |
| BI/semantic consumption      | bi-consumption.md                            | adapters |
| Data contracts + schema      | metadata-policy.md + 02_SCHEMA_CHECKPOINT.md | policy   |
| Streaming ingestion (Kafka)  | streaming-realtime.md                        | adapters |
| Feature store + ML pipelines | feature-store-ml.md                          | adapters |
| Data APIs + sharing          | data-apis-sharing.md                         | adapters |

---

## Capability Map (Full)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform Overview](#data-platform---overview)

> **Goal**: Show complete platform capabilities without over-designing internals.

Key takeaways:

- Core defines contracts and policies; adapters and external systems implement them.
- Each capability maps to a clear boundary (core policy, adapter implementation, or external
  system).

| Capability              | Contract surface                 | Boundary         | Coverage             |
| ----------------------- | -------------------------------- | ---------------- | -------------------- |
| Ingestion and IO        | `source.*`/`sink.*` + connectors | adapters         | Extension            |
| Orchestration + runtime | PipelineSpec + AdapterContext    | adapters         | Extension            |
| PIT/CDC/backfill        | `checkpoint.*` + `backfill.*`    | adapters         | Extension            |
| Catalog + lineage       | `catalog.*` + `lineage.emit`     | adapters         | Extension            |
| Data quality            | `quality.*`                      | adapters         | Extension            |
| Governance + audit      | `governance.*` + `audit.*`       | adapters + IAM   | Extension + External |
| Storage + serving       | dataset engines                  | external systems | External             |
| BI + semantic layer     | `bi.*` + catalog                 | adapters         | Extension            |
| Streaming + real-time   | `trigger.*` + stream connectors  | adapters         | Extension            |
| Feature store + ML      | feature metadata + lineage       | adapters         | Extension            |
| Data sharing + APIs     | `catalog.*` + access policies    | adapters         | Extension            |

Notes:

- “External” means the platform integrates but does not implement the engine.
- “Extension” means optional adapters provide the capability without core changes.
- See [Data Platform - Integration Recommendations](integration-recommendations.md) for
  practical
  integration options.

---

## Operating Model

| Mode             | Owner       | Delivery            |
| ---------------- | ----------- | ------------------- |
| Self-serve       | analyst/dev | scripts + metadata  |
| Platform-managed | platform    | adapters + policies |
| Hybrid           | shared      | gated promotion     |

Notes:

- The platform owns runtime policy and secrets.
- Users own scripts and metadata within policy bounds.

---

## Platform Architecture - Overview

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform Overview](#data-platform---overview)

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

---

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

---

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

---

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

---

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
> - guides/usage/enterprise-positioning.md (Section 9, patterns).
> - guides/usage/code-examples.md (Section 11, examples).
>
> **Metadata keys**:
>
> - SSOT: `di_effect_data/pkgdata/policy/registry.toml` (policy registry).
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

---

## Section Index

This document is split into focused sections:

- [Contents](#overview-contents)
- [Goals and Non-Goals](#goals-and-non-goals)
- [Reader Paths - Fast Track](#reader-paths---fast-track)
- [Terminology Alignment](#terminology-alignment)
- [Runtime Semantics Alignment](#runtime-semantics-alignment)
- [First Principles](#first-principles)
- [Dao -> Fa -> Shu -> Yong Map](#dao---fa---shu---yong-map)
- [Foundations and Constraints](#foundations-and-constraints)
- [Optimal Balance - Under Constraints](#optimal-balance---under-constraints)
- [Integration Strategy](#integration-strategy)
- [Data Platform Positioning](#data-platform-positioning)
- [Cross-Scenario Convergence (Dao -> Fa -> Shu ->
  Yong)](#cross-scenario-convergence-dao---fa---shu---yong)
- [Unified Substrate (Shared Contracts)](#unified-substrate-shared-contracts)
- [Ultimate Form - End-State Architecture](#ultimate-form---end-state-architecture)
- [Evolution Path - From Data Platform to Multi-Scenario
  Fabric](#evolution-path---from-data-platform-to-multi-scenario-fabric)
- [Execution Roadmap - Quant Platform (Batch First, PIT
  Required)](#execution-roadmap---quant-platform-batch-first-pit-required)
- [BI and Consumption](#bi-and-consumption)
- [Capability Coverage (Minimum)](#capability-coverage-minimum)
- [Capability Map (Full)](#capability-map-full)
- [Platform Architecture - Overview](#platform-architecture---overview)
- [Architecture Overview](#architecture-overview)
- [Extensibility Contract](#extensibility-contract)
- [Resolved Questions - Logic](#resolved-questions---logic)

For cross-links and navigation, use the section index above.
