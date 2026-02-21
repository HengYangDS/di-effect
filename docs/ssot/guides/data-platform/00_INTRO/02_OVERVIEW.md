# Data Platform - Overview

- **Last Updated**: 2026-02-09
- **Scope**: di-effect-core extensions (data platform DSL + orchestration adapters)
- **Status**: Active
- **Maturity**: Draft (design-ready)
- **Reference map**: This document (Dao -> Fa -> Shu -> Yong)

> **Thesis**: A policy-first data platform DSL built on a stable DI-Effect kernel, with adapters that enable broad integration.
>
> **SSOT**:
>
> - ADR-034 defines PipelineSpec/StepSpec and metadata schema.
> - ADR-035 defines adapter contracts and parity rules.
> - This guide mirrors those decisions for human readers.
>
> **App-layer minimization SSOT**:
>
> - guides/usage/03_ENTERPRISE_POSITIONING.md (Section 9, patterns).
> - guides/usage/01_CODE_EXAMPLES.md (Section 11, examples).
>
> **Metadata keys**:
>
> - SSOT: `di_effect_data/policy/registry.toml` (policy registry).
> - Appendix A in [90_APPENDIX.md](../90_APPENDIX.md#appendix-a-policy-dsl---metadata-keys) is the documentation mirror.
> - CI enforces policy registry lint in strict mode; runtime warns and preserves unknown keys.
> - Governance-sensitive deployments should include `audit.sink` and `ownership.team` (`ownership.contact` recommended).
> - Enable the governance validation profile; otherwise default to base.
>
> **Execution protocol**:
>
> - Spec/Plan/Runner architecture and 00_04 coverage live in [13_SPEC_PLAN_RUNNER.md](../13_SPEC_PLAN_RUNNER.md).

- **Index**: [README.md](../README.md)
- **Back**: [../README.md](../README.md)
- **Spec/Plan/Runner**: [13_SPEC_PLAN_RUNNER.md](../13_SPEC_PLAN_RUNNER.md)

______________________________________________________________________

## Contents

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
- [Cross-Scenario Convergence (Dao -> Fa -> Shu -> Yong)](#cross-scenario-convergence-dao---fa---shu---yong)
- [Unified Substrate (Shared Contracts)](#unified-substrate-shared-contracts)
- [Ultimate Form - End-State Architecture](#ultimate-form---end-state-architecture)
- [Evolution Path - From Data Platform to Multi-Scenario Fabric](#evolution-path---from-data-platform-to-multi-scenario-fabric)
- [Execution Roadmap - Quant Platform (Batch First, PIT Required)](#execution-roadmap---quant-platform-batch-first-pit-required)
- [BI and Consumption](#bi-and-consumption)
- [Capability Coverage (Minimum)](#capability-coverage-minimum)
- [Capability Map (Full)](#capability-map-full)
- [Platform Architecture - Overview](#platform-architecture---overview)

**Continued**:

- [Architecture Overview](#architecture-overview)
- [Extensibility Contract](#extensibility-contract)
- [Resolved Questions - Logic](#resolved-questions---logic)

______________________________________________________________________

## Goals and Non-Goals

| Type      | Items                                                                                                                                                                                                                                     |
| --------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Goals     | Deliver an enterprise data platform DSL with minimal app code; preserve core semantics and stability; integrate broadly via adapters; enforce governance, observability, and auditability; keep Python 3.6-3.13 and reuse mature packages |
| Non-goals | No semantic changes to core Effect/Result/Computation/Injector; no vendor runtime in core; no custom config language in core; no implicit async or parallelism in sync path; no replacement of external orchestrators or storage engines  |

______________________________________________________________________

## Reader Paths - Fast Track

- **Adapter implementer**: ADR-035 Decision + Contract Clarifications.
  Guide sections: Local Run Parity, Runtime Context Normalization, Policy Conflict Resolution, Adapter Template.
- **DSL author**: ADR-034 Decision + Contract Clarifications; guide sections on Minimal DSL Template, Step Rules, and Policy Conflict Resolution.
- **Platform owner**: guide sections on CI gates, promotion gates, governance, and acceptance checklists; ADR-020 for extension boundaries.
- **Reviewer**: ADR-034/035 acceptance gates + guide acceptance checklist; verify determinism, parity, and runtime semantics alignment.

Reader guide convention:
Use the "Reader guide" line as a quick hint. Unless noted, validation follows the policy registry.

```mermaid
%%{init: {"theme": "neutral", "flowchart": {"nodeSpacing": 30, "rankSpacing": 36, "padding": 4, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontSize": "12px"}}}%%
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

______________________________________________________________________

## Terminology Alignment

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

______________________________________________________________________

## Runtime Semantics Alignment

- Result carries business failures; exceptions carry platform failures (ADR-023/ADR-028).
- Computation is a policy wrapper and delegates execution to Injector; adapters never execute business logic.
- Dependency resolution happens inside step execution (Injector/AsyncInjector), not in orchestrator DAG construction.
- Adapters must preserve Result/exception boundaries and must not reclassify errors.
- Hooks emit data-only payloads; logging/exporters remain outside core (ADR-011/ADR-027).

______________________________________________________________________

## First Principles

1. The core is small, stable, and deterministic. Everything else is an extension.
1. Boundaries are explicit. Business errors live in Result; platform errors are exceptions.
1. Code-as-config is the default. Metadata is typed and validated.
1. Separation of concerns is enforced. Scripts, orchestration, and runtime policy stay independent.
1. Integrations are adapters. Optional dependencies never pollute the core.
1. Observability and governance are first-class, not afterthoughts.

______________________________________________________________________

## Dao -> Fa -> Shu -> Yong Map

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
- See [00_04_FULL_PICTURE_PROGRESS.md](../../../planning/00/04_FULL_PICTURE_PROGRESS.md) for the full map.

______________________________________________________________________

## Foundations and Constraints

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

______________________________________________________________________

## Optimal Balance - Under Constraints

| Tension                         | Decision                                          | Rationale                              |
| ------------------------------- | ------------------------------------------------- | -------------------------------------- |
| Core stability vs features      | Keep core minimal; add integrations in extensions | Stable kernel and long-term evolution  |
| DSL brevity vs clarity          | Small builder, explicit names                     | Readable and audit-friendly            |
| Type safety vs flexibility      | Typed config + DI overrides                       | Safe defaults with escape hatches      |
| Performance vs abstraction      | Compiled plans + caching                          | Low overhead and predictable latency   |
| Integration breadth vs coupling | Adapter per domain                                | Decoupled upgrades and minimal lock-in |
| Governance vs velocity          | Policy metadata + gated promotion                 | Compliance without blocking iteration  |

______________________________________________________________________

## Integration Strategy

Goal: integrate broadly without coupling core to vendor runtimes.

Key takeaways:

- Core stays untouched; adapters absorb vendor change.
- Integration is layered: providers, adapters, IO managers, hooks.
- Metadata is the contract that keeps integrations coherent.
- Data platform remains the reference scenario for the shared substrate.

### Integration Surface Matrix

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

______________________________________________________________________

## Data Platform Positioning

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

### Platform Service Map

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

______________________________________________________________________

## Cross-Scenario Convergence (Dao -> Fa -> Shu -> Yong)

> **Goal**: Expand the Dao -> Fa -> Shu -> Yong map across data platform, ML, research, BI, and AI.

Key takeaways:

- Each scenario is a different "Yong" surface anchored to the same Dao/Fa/Shu substrate.
- Data platform remains the reference because it touches every boundary (PIT/CDC, governance, and orchestration).
- ML, strategy research, BI, and AI are additive layers, not divergent runtimes.

### Scenario Map (Condensed)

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

______________________________________________________________________

## Unified Substrate (Shared Contracts)

> **Goal**: Re-state the common base after scenario expansion.

Shared contracts (SSOT):

- **Spec/Plan**: PipelineSpec/StepSpec and compiled plan order remain deterministic.
- **Metadata**: policy registry keys are the single policy surface for all scenarios.
- **Runtime context**: run_id/task_id/schedule_time/attempt/upstream_tasks are universal.
- **Event envelope**: hooks emit structured data, not logs or side effects.
- **Dataset identity**: stable dataset naming + versioning anchors lineage and audit.
- **Adapter parity**: local run semantics match orchestration exports.

______________________________________________________________________

## Ultimate Form - End-State Architecture

> **Goal**: Describe the target architecture in a single, unified statement.

End-state intent:

- A **policy-first data fabric** where all scenarios are expressed as specs.
- A **single execution kernel** (DI-Effect core) with many adapters, not many runtimes.
- A **unified metadata plane** that drives governance, lineage, and quality.
- A **self-serve surface** where teams add capabilities by authoring specs and metadata.
- A **composable integration layer** where connectors and adapters can be swapped without semantic drift.

Operational characteristics:

- Deterministic replay and PIT are guaranteed for all production datasets.
- Governance and audit are enforced by metadata, not ad-hoc code.
- Observability is data-first (events, lineage, quality signals).
- Release and promotion gates are policy-driven and automated.

______________________________________________________________________

## Evolution Path - From Data Platform to Multi-Scenario Fabric

> **Goal**: Show how the platform evolves without rewriting the kernel.

Phases (top-down):

1. **Kernel stabilization**: DI-Effect core + policy registry are stable and audited.
1. **Data platform baseline**: ingestion + PIT/CDC + quality + deterministic export.
1. **Governance hardening**: lineage, catalog, and audit sink in strict mode.
1. **Scenario expansion**: ML, BI, AI, and research layers adopt the same spec + policy contracts.
1. **Fabric convergence**: cross-domain workflows (features -> strategies -> BI) share lineage and policy gates.

Notes:

- This is additive: each phase builds on the previous without changing core semantics.
- The quant platform roadmap below is the concrete instantiation of phase 2+.

______________________________________________________________________

## Execution Roadmap - Quant Platform (Batch First, PIT Required)

> **Goal**: Provide a strict priority plan for minute-frequency quant workloads with PIT as a hard constraint.

Key takeaways:

- Batch is the primary lane; streaming is added after PIT/CDC stability.
- CDC + PIT (SCD2/zipper tables) are mandatory when upstream overwrites data.
- Data map and monitoring are Stage 1 items because replay/backfill depends on them.

Primary data path:

`sources (RDBMS/Redis/Kafka/FTP/S3/OSS/files) -> landing + CDC normalize -> PIT (DolphinDB) -> curated/serving -> downstream (BI/API/files)`

### Stage Priorities

| Stage | Focus                             | Scope (what must exist)                                                                                                                                                                                                                                                                      | Exit Criteria                                                                                                     |
| ----- | --------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------- |
| 0     | Batch functional closure          | SQL/script registry + hashes; RDBMS (MySQL primary) + file/FTP/S3/OSS batch reads; Redis batch snapshots; schema checkpoint (minimal); DolphinDB sink; multi-sink fanout; CSV/Parquet/Arrow export; minimal quality checks (row_count/schema/drift)                                          | End-to-end batch ETL runs from source to DolphinDB + file sinks and is reproducible                               |
| 1     | CDC + PIT reliability             | CDC normalization (op_type/op_ts/source_seq/hash); checkpoints/watermarks; PIT merge (SCD2/zipper); idempotent merges; replay/backfill; multi-source fusion + reconciliation; data map snapshot; monitoring baseline (CDC lag, PIT merge latency, failure rate) with MySQL binlog/redo first | As-of queries correct; overwrite sources retain history; CDC lag within SLA; replay produces consistent PIT state |
| 2     | Governance + consumption baseline | Catalog ingest + lineage export; data map UI/search; BI consumption from curated/serving; data API/sharing surfaces                                                                                                                                                                          | Datasets searchable; lineage visible; BI consumption stable; governance profile enforceable                       |
| 3     | Streaming extension               | Kafka/CDC streaming inputs; micro-batch parity with PIT; exactly-once/at-least-once strategy; streaming observability (watermark/backpressure)                                                                                                                                               | Streaming pipelines converge to the same PIT semantics as batch                                                   |
| 4     | Compliance + cost                 | RBAC/ABAC, redaction, audit retention, cost budgets                                                                                                                                                                                                                                          | Compliance auditable; cost/SLO governance enforced                                                                |
| 5     | Feature store + ML readiness      | Training snapshots + feature engineering; online feature publish; training dataset + labels; feature quality checks; catalog + lineage links                                                                                                                                                 | Features published online; training datasets reproducible; quality checks pass                                    |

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
| 0     | `examples/data_ingestion/rdbms_connector.py`, `examples/data_fusion/multi_sink.py`, `examples/data_ingestion/hybrid_storage.py`, `examples/data_ingestion/object_store.py`, `examples/data_ingestion/redis_snapshot.py`, `examples/data_ingestion/memmap_storage.py` | [RUN-21](../../reference/05_RUNBOOK_REGISTRY.md)                                                    |
| 1     | `examples/cdc_and_pit/cdc_to_pit.py`, `examples/cdc_and_pit/binlog_realtime.py`, `examples/data_fusion/multi_source_pit.py`, `examples/advanced_production/monitoring.py`                                                                                            | `tests/integration/data_platform/test_data_platform_examples.py` (stage1 + CDC/PIT)                 |
| 2     | `examples/advanced_production/governance.py`                                                                                                                                                                                                                         | `tests/integration/data_platform/test_data_platform_examples.py::test_stage2_governance_example`    |
| 3     | `examples/advanced_production/streaming.py`                                                                                                                                                                                                                          | `tests/integration/data_platform/test_data_platform_examples.py::test_stage3_streaming_example`     |
| 4     | `examples/advanced_production/compliance.py`                                                                                                                                                                                                                         | `tests/integration/data_platform/test_data_platform_examples.py::test_stage4_compliance_example`    |
| 5     | `examples/advanced_production/feature_store.py`                                                                                                                                                                                                                      | `tests/integration/data_platform/test_data_platform_examples.py::test_stage5_feature_store_example` |

Local evidence artifact: `var/evidence/run_20260209_daily_snapshot_v6/examples/data-platform-examples.log`

______________________________________________________________________

## BI and Consumption

> **Goal**: Make BI a first-class consumer without coupling the core to BI vendors.

Key takeaways:

- BI uses curated datasets and semantic layers, not core runtime changes.
- Semantic models live in external services and are integrated via adapters.
- Lineage, quality, and governance remain dataset-centric.

See [08_BI_CONSUMPTION.md](../08_BI_CONSUMPTION.md) for the full BI/semantic layer contract.

______________________________________________________________________

## Capability Coverage (Minimum)

> **Goal**: Confirm platform completeness without over-designing details.

| Capability                   | Where covered                                   | Boundary |
| ---------------------------- | ----------------------------------------------- | -------- |
| Ingestion and IO             | 04_CONNECTORS/                                  | adapters |
| Orchestration + runtime      | 01_DSL.md + 03_ADAPTERS.md                      | adapters |
| PIT/CDC/backfill             | 05_PIT_CDC/ + 07_OPERATIONS/                    | adapters |
| Governance/lineage/quality   | 06_GOVERNANCE_OBSERVABILITY.md + 90_APPENDIX.md | policy   |
| BI/semantic consumption      | 08_BI_CONSUMPTION.md                            | adapters |
| Data contracts + schema      | 02_METADATA_POLICY.md + 02_SCHEMA_CHECKPOINT.md | policy   |
| Streaming ingestion (Kafka)  | 09_STREAMING_REALTIME.md                        | adapters |
| Feature store + ML pipelines | 10_FEATURE_STORE_ML.md                          | adapters |
| Data APIs + sharing          | 11_DATA_APIS_SHARING.md                         | adapters |

______________________________________________________________________

## Capability Map (Full)

> **Goal**: Show complete platform capabilities without over-designing internals.

Key takeaways:

- Core defines contracts and policies; adapters and external systems implement them.
- Each capability maps to a clear boundary (core policy, adapter implementation, or external system).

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
- See [12_INTEGRATION_RECOMMENDATIONS.md](../12_INTEGRATION_RECOMMENDATIONS.md) for practical integration options.

### Operating Model

| Mode             | Owner       | Delivery            |
| ---------------- | ----------- | ------------------- |
| Self-serve       | analyst/dev | scripts + metadata  |
| Platform-managed | platform    | adapters + policies |
| Hybrid           | shared      | gated promotion     |

Notes:

- The platform owns runtime policy and secrets.
- Users own scripts and metadata within policy bounds.

______________________________________________________________________

## Platform Architecture - Overview

> **Goal**: Show the platform boundary and runtime dependencies.

Key takeaways:

- Specs and policies live in the platform layer.
- Execution lives in orchestrators and runtime systems.
- Governance surfaces through adapters, not core.

```mermaid
%%{init: {"theme": "neutral", "flowchart": {"nodeSpacing": 30, "rankSpacing": 36, "padding": 4, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontSize": "12px"}}}%%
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

Key takeaways:

- Application code builds specs; adapters export them.
- Core execution stays inside Injector/AsyncInjector.
- Orchestrators own scheduling and runtime.

```mermaid
%%{init: {"theme": "neutral", "flowchart": {"nodeSpacing": 30, "rankSpacing": 36, "padding": 4, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontSize": "12px"}}}%%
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

> **Goal**: Provide clear decisions based on constraints and first principles.

Key takeaways:

- Decisions align with core constraints.
- Each choice has an explicit rationale.

| Question                  | Decision                                                                                                           | Rationale                                         |
| ------------------------- | ------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------- |
| Streaming/micro-batch     | use `PipelineSpec.mode` + `partition.*`/`checkpoint.*` (no core types)                                             | preserve core purity, map to native orchestrators |
| Minimal runtime context   | `run_id`, `task_id`, `schedule_time`, `attempt`, `upstream_tasks`                                                  | smallest set for trace/retry/lineage              |
| Minimal checkpoint schema | `checkpoint.key`, `checkpoint.store.type`, `checkpoint.store.uri`, `checkpoint.interval`                           | replay/offsets without storage coupling           |
| Schema compatibility      | `schema.name`, `schema.version`, `schema.compatibility`, `schema.format`, `schema.registry`                        | decouple registry, keep contracts auditable       |
| Default quality/backfill  | `quality.profile=standard`; require `backfill.window` or `backfill.event_window` + idempotent sinks                | safety without early strictness                   |
| Parallel fan-out          | control via `resource.concurrency` or orchestrator pools                                                           | prevent hidden contention                         |
| PII governance            | governance is extension; require `governance.classification` + `governance.redact_keys`                            | policy enforcement external, metadata auditable   |
| SQL extraction            | `.sql` + `sql_step`/`extract_step` with `sql.path`/`sql.dialect`; DI provides `SqlExecutor`; sinks via IO managers | analyst logic separated from credentials/policy   |
| DolphinDB ELT             | `.dos` + `dolphindb_step`/`ddb.*`; no DF materialization by default                                                | in-db compute with lineage                        |
| Minimal app-layer ETL     | DSL sugar + metadata; providers/adapters own connectors/quality/lineage/orchestration                              | code-as-config stays small                        |

Notes:

- `checkpoint.store.type=redis` is protocol-based; Redis-compatible engines
  (for example, Dragonfly) are valid drop-in options.
