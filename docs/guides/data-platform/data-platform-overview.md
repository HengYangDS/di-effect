# Data Platform - Overview

- **Status**: Active
- **Last Updated**: 2026-03-27
- **Reference map**: [Data Platform Overview](README.md#data-platform---overview)
- **Back**: [Data Platform Guide](README.md)
- **Fast Read**: [Data Platform - Fast Read](README.md#data-platform---fast-read)
- **Architecture and Contracts**:
  [Data Platform - Ultimate Form](#ultimate-form---end-state-architecture)

Positioning, first principles, roadmap, and capability coverage extracted from the guide entrypoint.

---

## Overview Contents

- **Status**: Active
- **Last Updated**: 2026-03-27
- **Reference map**: [Data Platform Overview](#data-platform---overview)
- [Goals and Non-Goals](#goals-and-non-goals)
- [Reader Paths - Fast Track](#reader-paths---fast-track)
- [Terminology Alignment](#terminology-alignment)
- [Runtime Semantics Alignment](#runtime-semantics-alignment)
- [First Principles](#first-principles)
- [Tao -> Contracts -> Tools -> Applications Map][guide-tao-contracts-tools-applications-map]
- [Foundations and Constraints](#foundations-and-constraints)
- [Optimal Balance - Under Constraints](#optimal-balance---under-constraints)

**Continued**:

- [Integration Strategy](#integration-strategy)
- [Data Platform Positioning](#data-platform-positioning)
- [Platform Essentials (MECE)](#platform-essentials-mece)
- [Cross-Scenario Convergence (Tao -> Contracts -> Tools ->
  Applications)][guide-cross-scenario-convergence-tao-contracts-tools-applications]
- [Unified Substrate (Shared Contracts)](#unified-substrate-shared-contracts)
- [Ultimate Form - End-State Architecture](#ultimate-form---end-state-architecture)
- [Evolution Path - From Data Platform to Multi-Scenario
  Fabric][guide-evolution-path-from-data-platform-to-multi-scenario-fabric]
- [Execution Roadmap - Quant Platform (Batch First, PIT
  Required)][guide-execution-roadmap-quant-platform-batch-first-pit-required]
- [BI and Consumption](#bi-and-consumption)
- [Capability Coverage (Minimum)](#capability-coverage-minimum)
- [Capability Map (Full)](#capability-map-full)
- [Platform Architecture - Overview](#ultimate-form---end-state-architecture)

**Continued**:

- [Architecture Overview](#ultimate-form---end-state-architecture)
- [Extensibility Contract](#unified-substrate-shared-contracts)
- [Resolved Questions - Logic](#runtime-semantics-alignment)

---

## Goals and Non-Goals

- **Status**: Active
- **Last Updated**: 2026-03-27
- **Reference map**: [Data Platform Overview](#data-platform---overview)

| Type      | Items                                                                                                                                                                                                                                      |
| --------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Goals     | Deliver an enterprise data platform DSL with minimal app code; preserve core semantics and stability; integrate broadly via adapters; enforce governance, observability, and auditability; keep Python 3.12-3.14 and reuse mature packages |
| Non-goals | No semantic changes to core Effect/Result/Computation/Injector; no vendor runtime in core; no custom config language in core; no implicit async or parallelism in sync path; no replacement of external orchestrators or storage engines   |

---

## Reader Paths - Fast Track

- **Status**: Active
- **Last Updated**: 2026-03-27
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
- **Last Updated**: 2026-03-27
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
- **Last Updated**: 2026-03-27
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
- **Last Updated**: 2026-03-27
- **Reference map**: [Data Platform Overview](#data-platform---overview)

1. The core is small, stable, and deterministic. Everything else is an extension.
1. Boundaries are explicit. Business errors live in Result; platform errors are exceptions.
1. Code-as-config is the default. Metadata is typed and validated.
1. Separation of concerns is enforced. Scripts, orchestration, and runtime policy stay independent.
1. Integrations are adapters. Optional dependencies never pollute the core.
1. Observability and governance are first-class, not afterthoughts.

---

## Tao -> Contracts -> Tools -> Applications Map

- **Status**: Active
- **Last Updated**: 2026-03-27
- **Reference map**: [Data Platform Overview](#data-platform---overview)

> **Goal**: Bind first principles to the data platform reference scenario.

Tao (invariants):

- Single runtime truth: Result/Effect/Computation is the only execution engine.
- Deterministic compile: spec -> graph -> plan is stable and repeatable.
- Explicit boundaries: dependencies, scopes, and policies are declared, not inferred.
- Observability contract: hooks/events emit structured data, not log text.
- No shadow models: DSL/adapters never introduce parallel semantics.

Contracts (runtime boundary):

- Effect runtime: Result/Effect/Computation define execution semantics.
- DI graph: DepKey + DependencyGraph define wiring and lifecycle boundaries.
- Scope + policy: runtime context and enforcement live in core.
- Event envelope: uniform schema for observability and audit.

Tools (composition tools):

- Spec layer: PipelineSpec/StepSpec + MetadataPolicy are the platform model.
- Plan layer: spec compilation + plan runner are the execution bridge.
- Adapter layer: db/stream/cloud/orchestration connectors remain external.
- Utility layer: compat + stdlib enable safe, ergonomic composition.

Applications (data platform solutions):

- Ingestion + PIT/CDC + backfill as spec-driven pipelines.
- Quality, governance, and lineage as metadata-backed gates.
- Serving exports and BI handoff as adapter-owned workflows.

Common substrate across scenarios:

- ML, strategy research, BI, and AI reuse the same spec/plan/runtime substrate.
- Data platform is the reference scenario because it exercises every layer.
- See [Architecture Map and Progress Ledger][planning-eco-004-architecture-map-and-progress-ledger]
  for the full map.

---

## Foundations and Constraints

- **Status**: Active
- **Last Updated**: 2026-03-27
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

- Python 3.12-3.14 with TypeVar registry (ADR-009).
- Optional adapters keep core dependency-robust (ADR-020).
- Config is external and typed (ADR-021).
- Observability returns data; no printing (ADR-011).
- Async is opt-in; sync remains deterministic (ADR-010/014).

---

## Optimal Balance - Under Constraints

- **Status**: Active
- **Last Updated**: 2026-03-27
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
- **Last Updated**: 2026-03-27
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
| Quality             | Repo quality checks, optional GX/Soda/Pandera probes                                               | Quality evidence adapters       | Fail or warn                |
| Catalog/Lineage     | DataHub, OpenMetadata, OpenLineage                                                                 | Catalog adapters                | Publish metadata            |
| Schema              | PyArrow contracts, optional Pandera probe                                                          | Schema adapters                 | Versioned contracts         |
| Governance          | RBAC, PII redaction                                                                                | Governance adapters             | Policy enforcement          |

### Integration Patterns

Patterns:

- Providers for external clients (db/cache/queue).
- Step adapters for compute backends (Dask/Ray).
- Dataset IO managers for storage and lineage.
- Orchestrator adapters for scheduling and context binding.
- Hooks for metrics, tracing, and audit events.
- Quality evidence adapters for validation and gating; external engines remain optional probes until
  promoted by an owned contract.
- Catalog adapters for data map registration.

**Continued**:

- Schema adapters for versioning and compatibility.
- Governance adapters for access control and redaction.

---

## Data Platform Positioning

- **Status**: Active
- **Last Updated**: 2026-03-27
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

| Layer         | Service        | Responsibility                                          | Extension                                 |
| ------------- | -------------- | ------------------------------------------------------- | ----------------------------------------- |
| Ingestion     | connectors     | RDBMS, file, ftp, s3/oss, api                           | `di-effect-adapters`, `di-effect-surface` |
| Transform     | SQL/DolphinDB  | `.sql`/`.dos` execution                                 | `di-effect-adapters`                      |
| Compute       | distributed    | Dask/Ray execution                                      | `di-effect-data`                          |
| Orchestration | adapters       | Airflow/Dagster/Prefect/DS                              | `di-effect-orchestration`                 |
| Quality       | validation     | Repo quality evidence + optional GX/Soda/Pandera probes | `di-effect-governance`                    |
| Catalog       | metadata       | DataHub, OpenMetadata                                   | `di-effect-governance`                    |
| Lineage       | graph export   | OpenLineage                                             | `di-effect-governance`                    |
| Observability | metrics/traces | hooks + OTel                                            | `di-effect-observability`                 |
| Governance    | policies       | RBAC/ABAC, redaction                                    | `di-effect-governance`                    |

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

## Cross-Scenario Convergence (Tao -> Contracts -> Tools -> Applications)

- **Status**: Active
- **Last Updated**: 2026-03-27
- **Reference map**: [Data Platform Overview](#data-platform---overview)

> **Goal**: Expand the Tao -> Contracts -> Tools -> Applications map across data platform, ML,
> research, BI, and AI.

Key takeaways:

- Each scenario is a different application surface anchored to the same Tao/contracts/tools
  substrate.
- Data platform remains the reference because it touches every boundary (PIT/CDC, governance, and
  orchestration).
- ML, strategy research, BI, and AI are additive layers, not divergent runtimes.

---

## Scenario Map (Condensed)

**Data platform (reference)**:

- Tao: deterministic spec -> plan; PIT correctness; explicit policy metadata.
- Contracts: PipelineSpec + MetadataPolicy + AdapterContext.
- Tools: connectors, PIT/CDC adapters, plan runner, orchestration export.
- Applications: ingestion, backfill, serving exports, governance audit.

**ML platform**:

- Tao: reproducibility, dataset identity, feature lineage, model governance.
- Contracts: dataset/feature metadata keys (`feature.*`, `training.*`, `model.*`).
- Tools: feature store adapters, training runners, evaluation exporters.
- Applications: training pipelines, model registry, online/offline feature sync.

**Strategy research (quant)**:

- Tao: point-in-time correctness, deterministic backtests, explicit data scopes.
- Contracts: universe/signal/policy metadata (`universe.*`, `signal.*`, `backtest.*`).
- Tools: PIT/CDC pipelines + backtest runners + dataset snapshots.
- Applications: daily research runs, portfolio simulations, strategy promotion gates.

**BI/analytics**:

- Tao: semantic layer decoupled from runtime; dataset contracts are stable.
- Contracts: dataset + metric definitions (`dataset.*`, `bi.*`, `metric.*`).
- Tools: BI adapters, dataset exports, caching and semantic models.
- Applications: dashboards, self-serve analysis, controlled data sharing.

**AI integration**:

- Tao: auditable prompts and data access; policy-enforced retrieval.
- Contracts: retrieval metadata (`rag.*`, `prompt.*`, `guardrail.*`, `audit.*`).
- Tools: vector store adapters, LLM clients, MCP integrations.
- Applications: RAG workflows, policy-gated copilots, audit-ready traces.

---

## Unified Substrate (Shared Contracts)

- **Status**: Active
- **Last Updated**: 2026-03-27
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
- **Last Updated**: 2026-03-27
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
- **Last Updated**: 2026-03-27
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
- **Last Updated**: 2026-03-27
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
| 0     | Batch functional closure          | SQL/code artifact registry + hashes; RDBMS (MySQL primary) + file/FTP/S3/OSS batch reads; Redis batch snapshots; schema checkpoint (minimal); DolphinDB sink; multi-sink fanout; CSV/Parquet/Arrow export; minimal quality checks (row_count/schema/drift)                                  | End-to-end batch ETL runs from source to DolphinDB + file sinks and is reproducible                               |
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

| Stage | Evidence anchor (examples)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         | Verification                                                                                                                                                                   |
| ----- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| 0     | [`examples/data_platform/ingestion/connectors/rdbms.py`](../../../examples/data_platform/ingestion/connectors/rdbms.py), [`examples/data_platform/fusion/multi_sink.py`](../../../examples/data_platform/fusion/multi_sink.py), [`examples/data_platform/ingestion/storage/hybrid.py`](../../../examples/data_platform/ingestion/storage/hybrid.py), [`examples/data_platform/ingestion/storage/object_store.py`](../../../examples/data_platform/ingestion/storage/object_store.py), [`examples/data_platform/ingestion/connectors/redis.py`](../../../examples/data_platform/ingestion/connectors/redis.py), [`examples/data_platform/ingestion/storage/memmap.py`](../../../examples/data_platform/ingestion/storage/memmap.py) | [RUN-21](../reference/runbook-registry.md)                                                                                                                                     |
| 1     | [`examples/data_platform/cdc_pit/cdc_to_pit.py`](../../../examples/data_platform/cdc_pit/cdc_to_pit.py), [`examples/data_platform/cdc_pit/binlog_realtime.py`](../../../examples/data_platform/cdc_pit/binlog_realtime.py), [`examples/data_platform/fusion/multi_source_pit.py`](../../../examples/data_platform/fusion/multi_source_pit.py), [`examples/data_platform/observability/pipeline_monitoring.py`](../../../examples/data_platform/observability/pipeline_monitoring.py)                                                                                                                                                                                                                                               | [`tests/integration/data_platform/test_data_platform_examples.py`](../../../tests/integration/data_platform/test_data_platform_examples.py) (stage1 + CDC/PIT)                 |
| 2     | [`examples/data_platform/governance/catalog_access.py`](../../../examples/data_platform/governance/catalog_access.py)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              | [`tests/integration/data_platform/test_data_platform_examples.py::test_stage2_governance_example`](../../../tests/integration/data_platform/test_data_platform_examples.py)    |
| 3     | [`examples/data_platform/streaming/micro_batch.py`](../../../examples/data_platform/streaming/micro_batch.py)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      | [`tests/integration/data_platform/test_data_platform_examples.py::test_stage3_streaming_example`](../../../tests/integration/data_platform/test_data_platform_examples.py)     |
| 4     | [`examples/data_platform/governance/compliance.py`](../../../examples/data_platform/governance/compliance.py)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      | [`tests/integration/data_platform/test_data_platform_examples.py::test_stage4_compliance_example`](../../../tests/integration/data_platform/test_data_platform_examples.py)    |
| 5     | [`examples/data_platform/feature_store/reference_pipeline.py`](../../../examples/data_platform/feature_store/reference_pipeline.py)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                | [`tests/integration/data_platform/test_data_platform_examples.py::test_stage5_feature_store_example`](../../../tests/integration/data_platform/test_data_platform_examples.py) |

Local evidence artifact:
`var/evidence/run_20260209_daily_snapshot_v6/examples/data-platform-examples.log`

---

## BI and Consumption

- **Status**: Active
- **Last Updated**: 2026-03-27
- **Reference map**: [Data Platform Overview](#data-platform---overview)

> **Goal**: Make BI a first-class consumer without coupling the core to BI vendors.

Key takeaways:

- BI uses curated datasets and semantic layers, not core runtime changes.
- Semantic models live in external services and are integrated via adapters.
- Lineage, quality, and governance remain dataset-centric.

This section is the current BI/semantic layer contract surface for the guide.

---

## Capability Coverage (Minimum)

- **Status**: Active
- **Last Updated**: 2026-03-27
- **Reference map**: [Data Platform Overview](#data-platform---overview)

> **Goal**: Confirm platform completeness without over-designing details.

| Capability                   | Where covered                                                                                                                                                        | Boundary |
| ---------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------- |
| Ingestion and IO             | [connectors.md](connectors.md)                                                                                                                                       | adapters |
| Orchestration + runtime      | [dsl.md](dsl.md) + [adapters.md](adapters.md)                                                                                                                        | adapters |
| PIT/CDC/backfill             | [pit-cdc/foundations.md](pit-cdc/foundations.md) + [operations.md](operations.md)                                                                                    | adapters |
| Governance/lineage/quality   | [governance-observability.md](governance-observability.md) + [appendix.md](appendix.md)                                                                              | policy   |
| BI/semantic consumption      | [BI and Consumption](#bi-and-consumption)                                                                                                                            | adapters |
| Data contracts + schema      | [governance-observability.md](governance-observability.md#data-quality-observability-catalog-lineage) + [connectors.md](connectors.md#csv-options-and-dialect-model) | policy   |
| Streaming ingestion (Kafka)  | [Capability Map (Full)](#capability-map-full)                                                                                                                        | adapters |
| Feature store + ML pipelines | [Capability Map (Full)](#capability-map-full)                                                                                                                        | adapters |
| Data APIs + sharing          | [Capability Map (Full)](#capability-map-full)                                                                                                                        | adapters |

---

## Capability Map (Full)

- **Status**: Active
- **Last Updated**: 2026-03-27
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
- See [Data Platform - Ecosystem Integration Mechanisms](ecosystem-integration-mechanisms.md) for
  practical integration options.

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

[guide-cross-scenario-convergence-tao-contracts-tools-applications]: #cross-scenario-convergence-tao---contracts---tools---applications
[guide-evolution-path-from-data-platform-to-multi-scenario-fabric]: #evolution-path---from-data-platform-to-multi-scenario-fabric
[guide-execution-roadmap-quant-platform-batch-first-pit-required]: #execution-roadmap---quant-platform-batch-first-pit-required
[guide-tao-contracts-tools-applications-map]: #tao---contracts---tools---applications-map
[planning-eco-004-architecture-map-and-progress-ledger]: ../../planning/archive/ecosystem/eco-004-architecture-map-and-progress-ledger.md
