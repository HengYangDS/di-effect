---
Status: stable
Date: 2026-04-14
---

# Architecture Map and Progress Ledger

- **Document Series**: 00 Planning (Part 4/4)
- **Previous**: [Closed-Loop Checklist (Ecosystem Completion)](eco-003-closed-loop-checklist.md)
- **Next**: -
- **Reading Time**: 15 minutes
- **Last Updated**: 2026-03-27
- **Status**: Archived
- **Status Notes**: SSOT progress tracking
- **Version**: 2.57
- **Decision Date**: 2026-02-10
- **Scope**: First-principles architecture map, DSL/graph SSOT, progress ledger
- **Owner**: Architecture Committee
- **Reference map**: [Planning Index](../README.md)

## Executive Summary

> **Section Goal**: Provide an architecture map and a visible progress ledger.

This document binds first-principles design to execution tracking. It answers "where we are" and
"what is next" while preserving SSOT, MECE, DRY, and SOLID.

Key outcomes:

- Tao -> Contracts -> Tools -> Applications layers map the philosophy to the implementation.
- Canonical models are explicit; DSL is sugar, not a second truth.
- Progress tracking is centralized with clear update rules and evidence pointers.
- Cross-scenario convergence is explicit (data, ML, research, BI, AI) with a single substrate.
- Package build targets are enforced as a policy gate (Hatch wheel include/sources).

---

## First-Principles Architecture (Tao -> Contracts -> Tools -> Applications)

> **Section Goal**: Map philosophy to implementable layers and package boundaries.

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart TB
 Tao["Tao Principles"]
 Contracts["Contracts Boundary"]
 Tools["Tools Layer"]
 Applications["Application Surfaces"]
 Tao --> Contracts --> Tools --> Applications
 classDef layer1 fill:#fafafa,stroke:#424242,stroke-width:2px,color:#212121
 classDef layer2 fill:#f5f5f5,stroke:#616161,stroke-width:2px,color:#212121
 classDef layer3 fill:#eeeeee,stroke:#757575,stroke-width:2px,color:#212121
 classDef highlight fill:#e8eaf6,stroke:#5c6bc0,stroke-width:2px,color:#1a237e
 class Tao layer1
 class Contracts layer2
 class Tools layer3
 class Applications highlight
```

| Layer        | Meaning                 | SSOT Anchors                                                                                    | Primary Artifacts                          |
| ------------ | ----------------------- | ----------------------------------------------------------------------------------------------- | ------------------------------------------ |
| Tao          | Principles + invariants | [Guidelines: Quick Reference (Docs Mirror)](../../../rules/guidelines/quick_reference.md), ADRs | SSOT rules, invariants, scope policies     |
| Contracts    | Runtime boundary        | core docs (01-04)                                                                               | Result/Effect/Computation, DI graph, scope |
| Tools        | Tools + composition     | compat + stdlib + DSL                                                                           | config, casting, logging, pipeline DSL     |
| Applications | Solutions + verticals   | extensions + data platform                                                                      | dataeng, orchestration, observability      |

**Rule**: The contract layer is the only runtime engine. Tooling and application layers compile into
the contract layer; they do not add new runtime layers.

### Tao: Invariants (First Principles)

- Single runtime truth: Result/Effect/Computation is the only execution engine.
- Deterministic compile: specs compile to stable graphs and plans (same input, same output).
- Explicit boundaries: dependencies, scopes, and policies are declared, not inferred.
- Observability is a contract: events and hooks are first-class, not logging afterthoughts.
- No shadow models: DSL and adapters never introduce new semantics outside canonical artifacts.

### Contracts: Runtime Boundary (Non-Negotiable Interfaces)

- Effect runtime: Result/Effect/Computation define execution semantics.
- DI graph: DepKey + DependencyGraph define wiring and lifecycle boundaries.
- Scope + policy: runtime context, policy rules, and enforcement live in core.
- Event envelope: structured signals are uniform across all tiers.

### Tools: Composition Tools (Canonical Builders)

- Spec layer: PipelineSpec/StepSpec + MetadataPolicy are the single data-platform model.
- Adapter layer: connectors (db/stream/cloud) bind external systems without changing the contract
  layer.
- Utility layer: compat + stdlib provide compatibility and ergonomic composition.
- Control layer: plan compiler + runner turn specs into executable plans.

### Applications: Scenario Composition (Data Platform as Reference)

Data platform is the reference scenario because it exercises every layer: spec + compile + policy +
connectors + governance + observability.

| Scenario                  | Canonical artifacts                    | Primary packages                                                | Notes                                                 |
| ------------------------- | -------------------------------------- | --------------------------------------------------------------- | ----------------------------------------------------- |
| Data platform (reference) | PipelineSpec + MetadataPolicy + Effect | data, dataeng, db, stream, dataframe, governance, observability | End-to-end ingestion, PIT/CDC, quality, and serving.  |
| ML platform               | PipelineSpec + Policy + Effect         | data, dataframe, distributed, observability, governance, ai     | Training/serving as pipelines with policy gates.      |
| Strategy research         | PipelineSpec + Effect                  | data, perf, serialization, db, stream                           | Backtest and signal generation reuse canonical plans. |
| Analytics/BI              | PipelineSpec + Connectors              | data, dataframe, db, web                                        | Dataset construction and export remain spec-driven.   |
| AI integration            | Effect + Policy + Events               | ai, api, perf, observability                                    | Tool orchestration and caching via core runtime.      |

### Cross-Scenario Substrate (Common Ground)

- Spec -> compile -> plan -> run: one path across all scenarios.
- Policies and metadata are gates, not optional comments.
- Observability and lineage trace the same canonical IDs and edges.
- Adapters are replaceable; semantics stay in the contract layer.

---

## Canonical SSOT Model

> **Section Goal**: Define the single authoritative artifacts per concept.

| Concept               | Canonical Artifact                                                        | Owner                  | Notes                       |
| --------------------- | ------------------------------------------------------------------------- | ---------------------- | --------------------------- |
| Runtime semantics     | Result/Effect/Computation                                                 | di-effect-core         | One engine only             |
| Dependency graph      | DependencyGraph + DepKey                                                  | di-effect-core         | Explicit TypeKey/NameKey    |
| Pipeline structure    | PipelineSpec + StepSpec                                                   | di-effect-data         | Stable schema, compile-only |
| Metadata policy       | MetadataPolicy + registry                                                 | di-effect-data         | Validation order fixed      |
| Observability signals | Hook payloads + schema                                                    | di-effect-core         | Exporters are extensions    |
| Doc index             | [REGISTRY - Document Registry (SSOT)](../../operations/registry-guide.md) | Architecture Committee | SSOT registry for all docs  |

SSOT rules:

- One canonical artifact per concept; all sugar compiles into it.
- Canonical artifacts carry stable IDs and metadata for observability.
- No re-export layers; import from the owning package directly.

Data platform execution protocol detail: [Data Platform - Spec/Plan/Runner Architecture][ref-1].
Reference map for Tao -> Contracts -> Tools -> Applications: [Data Platform - Overview][ref-2].

---

## DSL Minimalism and Deterministic Compile

> **Section Goal**: Minimize syntax while preserving explicitness and debuggability.

Design rules:

1. Canonical edges live in EdgeSpec; DSL is a sugar layer only.
1. DSL expressions compile into EdgeSpec with `edge_origin` metadata.
1. Linear flows may omit explicit edges; the compiler expands deterministically.
1. The compiled graph is immutable and hash-stable (same input -> same output).

```python
# Pseudocode: DSL sugar -> canonical edges + origin metadata.
spec = pipeline(
    steps=[extract, transform, load_a, load_b],
    edges=flow(extract >> transform >> [load_a, load_b]),
)
compiled = compile_pipeline(spec)
assert compiled.edges == [
    ("extract", "transform"),
    ("transform", "load_a"),
    ("transform", "load_b"),
]
assert compiled.edge_meta[("extract", "transform")].origin == "flow"
```

**Result**: minimal author syntax, explicit canonical graph, deterministic compile, and stable
debugging/observability anchors.

---

## Progress Snapshot (Single Source)

> **Section Goal**: Provide an at-a-glance progress map with evidence.

Status derives from the SSOT checklists and test reports. Update here only when the underlying
evidence changes.

| Area                                         | Status   | Evidence                                                                              | Notes                                                                 |
| -------------------------------------------- | -------- | ------------------------------------------------------------------------------------- | --------------------------------------------------------------------- |
| Core + compat + stdlib                       | Complete | 00_02, 00_03                                                                          | Runtime contracts closed                                              |
| Tier 2-5 extensions                          | Complete | 00_01, 00_02, 00_03                                                                   | Adapters are extension-only                                           |
| Data platform guides                         | Complete | guides/data-platform                                                                  | SSOT docs + PoCs + convergence map                                    |
| Quality gates                                | Complete | var/evidence/run_20260209_daily_snapshot_v6/policy/policy-gates.log                   | Coverage + policy gates (incl. metadata + build targets)              |
| Test matrix (py36-py313)                     | Complete | var/evidence/run_20260208_matrix_py36_py313_v2/matrix-tests.log                       | 0 skips, full bootstrap                                               |
| Integration stack + connector tests          | Complete | var/evidence/run_20260208_integration_suite_real_v3/integration-suite.log             | Real connector run (DI_EFFECT_IT_REAL=1) with MSSQL enabled.          |
| Integration stack (heavy)                    | Complete | var/evidence/run_20260208_integration_stack_heavy_v3/integration-stack.log            | Heavy profile (MSSQL + DolphinDB) healthy.                            |
| Data platform examples (non-e2e)             | Complete | var/evidence/2026-02-25_data_platform_examples/data-platform-examples.log             | Stage 0/1 examples only.                                              |
| Data platform e2e (quant daily)              | Complete | var/evidence/run_20260209_data_platform_e2e_v2/data-platform-examples.log             | Quant daily e2e (include_e2e; DolphinDB optional).                    |
| Data platform golden path                    | Complete | var/evidence/run_20260209_daily_snapshot_v6/golden-path/data-platform-golden-path.log | Golden path runner evidence captured.                                 |
| Daily evidence snapshots                     | Complete | var/evidence/run_20260209_daily_snapshot_v6/daily-snapshot.log                        | Policy + golden path + examples/e2e captured under snapshot evidence. |
| Integration + e2e Allure                     | Complete | var/evidence/2026-02-06_114927/allure-integration-e2e.log                             | Single-file Allure report                                             |
| Full test Allure                             | Complete | var/evidence/2026-02-06_204747/allure-full.log                                        | Unit + integration + e2e + property                                   |
| Performance checks + compile/cache profiling | Complete | var/evidence/2026-02-06_115334/                                                       | Performance checks include plan cache stats                           |
| Compilation/cache benchmark refresh          | Complete | var/evidence/2026-02-25_perf_profile_cache_compile/benchmarks.log                     | Cache + compilation benchmarks (hot path refresh).                    |
| Observability label normalization            | Complete | var/evidence/2026-02-24_label_normalization/run-tests.log                             | Core + observability label parity                                     |

---

## Progress Update Protocol

> **Section Goal**: Keep doc-driven execution and avoid drift.

Update order:

1. Update SSOT doc (design change).
1. Implement code (compile to canonical artifacts).
1. Run policy gates and tests.
1. Update this progress snapshot and the alignment checklist.
1. Refresh doc counts.

**Source of truth**: [`eco-002-ssot-alignment-checklist.md`](eco-002-ssot-alignment-checklist.md)
for alignment and [`eco-003-closed-loop-checklist.md`](eco-003-closed-loop-checklist.md) for closure
evidence.

---

## Next Actions (Semantic Priority Lanes)

> **Section Goal**: Keep a clear, prioritized short-term focus.

Immediate:

- Publish packages once registry credentials are available.

Near-Term:

- Maintain compilation/cache profiling evidence cadence (last refresh 2026-02-25).
- Maintain observability label normalization parity (last refresh 2026-02-24).

Sustainment:

- Expand migration/enterprise rollout templates (completed 2026-02-24; see
  guides/usage/migration-guide.md).
- Maintain data-platform CDC/PIT PoC smoke tests (last refresh 2026-02-25; evidence
  var/evidence/2026-02-25_cdc_pit_smoke/pipeline-specs.log).

---

## Ultimate Evolution Path (Tao -> Contracts -> Tools -> Applications)

> **Section Goal**: Define the long-range path from principles to scalable delivery.

Path (single runtime truth throughout):

1. Tao: lock invariants and canonical artifacts; forbid shadow semantics.
1. Contracts: harden deterministic compile + stable plan IDs; policy gates remain non-negotiable.
1. Tools: expand evidence tooling (plan diff, profiling, replay) and adapter conformance.
1. Applications: grow scenario templates (data platform first) without adding semantics.
1. Feedback: evidence-driven optimization loops for policy, observability, and performance.

---

## Version History

| Version | Date       | Notes                                                                                                  |
| ------- | ---------- | ------------------------------------------------------------------------------------------------------ |
| 2.57    | 2026-02-25 | Refresh CDC/PIT PoC smoke evidence.                                                                    |
| 2.56    | 2026-02-25 | Refresh perf profiling benchmarks + data platform example evidence.                                    |
| 2.55    | 2026-02-25 | Refresh observability label normalization evidence.                                                    |
| 2.54    | 2026-02-24 | Expand migration/enterprise rollout template guidance.                                                 |
| 2.53    | 2026-02-24 | Refresh cache/compilation benchmark evidence (hot path profiling).                                     |
| 2.52    | 2026-02-10 | Add ultimate evolution path and update metadata.                                                       |
| 2.51    | 2026-02-09 | Refresh daily snapshot evidence (policy + golden path + examples/e2e).                                 |
| 2.50    | 2026-02-09 | Refresh policy gate evidence after readme metadata alignment.                                          |
| 2.49    | 2026-02-09 | Refresh daily snapshot evidence after patch-level marker alignment.                                    |
| 2.48    | 2026-02-09 | Refresh daily snapshot evidence (policy + golden path + examples/e2e).                                 |
| 2.47    | 2026-02-09 | Refresh policy gate evidence after py36 optional dependency alignment.                                 |
| 2.46    | 2026-02-09 | Refresh daily snapshot evidence (policy + golden path + examples/e2e).                                 |
| 2.45    | 2026-02-09 | Refresh data platform examples evidence (DolphinDB enabled).                                           |
| 2.44    | 2026-02-09 | Refresh data platform e2e evidence (DolphinDB enabled).                                                |
| 2.43    | 2026-02-09 | Refresh daily snapshot evidence (policy + golden path).                                                |
| 2.42    | 2026-02-09 | Refresh data platform examples + e2e evidence.                                                         |
| 2.41    | 2026-02-09 | Refresh daily snapshot evidence (policy + golden path).                                                |
| 2.40    | 2026-02-09 | Refresh integration suite evidence (MSSQL healthy).                                                    |
| 2.39    | 2026-02-08 | Add integration stack evidence (heavy profile).                                                        |
| 2.38    | 2026-02-08 | Refresh data platform examples + e2e evidence.                                                         |
| 2.37    | 2026-02-08 | Refresh daily snapshot evidence (policy + golden path).                                                |
| 2.36    | 2026-02-08 | Refresh integration suite evidence (MSSQL enabled).                                                    |
| 2.35    | 2026-02-08 | Replace placeholder evidence IDs for Allure/performance/labels.                                        |
| 2.34    | 2026-02-08 | Refresh matrix evidence (py36-py313).                                                                  |
| 2.33    | 2026-02-08 | Refresh data platform e2e evidence (DolphinDB optional).                                               |
| 2.32    | 2026-02-08 | Capture real integration suite evidence (MSSQL skipped).                                               |
| 2.31    | 2026-02-08 | Split data platform examples vs e2e evidence; refresh examples run.                                    |
| 2.30    | 2026-02-08 | Capture base-profile integration suite evidence.                                                       |
| 2.29    | 2026-02-08 | Refresh data platform examples + e2e evidence.                                                         |
| 2.28    | 2026-02-08 | Align policy gate evidence with daily snapshot run.                                                    |
| 2.27    | 2026-02-08 | Capture golden path + daily snapshot evidence.                                                         |
| 2.26    | 2026-02-08 | Refresh policy gate evidence after golden path + snapshot updates.                                     |
| 2.25    | 2026-02-08 | Add golden path runner + daily snapshot orchestration (pending evidence).                              |
| 2.24    | 2026-02-08 | Add policy gate evidence tagging and update runbook reference.                                         |
| 2.23    | 2026-02-08 | DRY script bootstrap and refresh policy gate evidence.                                                 |
| 2.22    | 2026-02-08 | Refresh policy gate evidence after pycache bootstrap.                                                  |
| 2.21    | 2026-02-08 | Fix DolphinDB volume mount and refresh data platform examples evidence (including e2e).                |
| 2.20    | 2026-02-08 | Refresh data platform examples evidence (including e2e).                                               |
| 2.19    | 2026-02-08 | Refresh data platform examples evidence after schema contract updates.                                 |
| 2.18    | 2026-02-08 | Add data-platform evidence snapshots, dataset identity checks, and artifact hygiene smoke.             |
| 2.17    | 2026-02-08 | Generalize evidence paths to `var/evidence/<run_id>/`                                                  |
| 2.16    | 2026-02-08 | Refresh next actions (data-platform gate + artifact hygiene)                                           |
| 2.15    | 2026-02-08 | Add cross-scenario convergence map and build target policy gate                                        |
| 2.14    | 2026-02-07 | Refresh policy gate evidence after CSV options SSOT update and doc count update                        |
| 2.14    | 2026-02-07 | Refresh policy gate evidence after CSV options SSOT update                                             |
| 2.13    | 2026-02-07 | Expand Tao/contracts/tools/applications narrative with scenario substrate and data-platform reference. |
| 2.12    | 2026-02-06 | Normalize evidence references to var/evidence                                                          |
| 2.11    | 2026-02-06 | Reassert var/evidence as canonical evidence root                                                       |
| 2.10    | 2026-02-06 | Refresh policy gate evidence after progress ledger updates                                             |
| 2.9     | 2026-02-06 | Refresh policy gate evidence after doc count update + evidence migration                               |
| 2.8     | 2026-02-06 | Move evidence directories into var/evidence and retire non-canonical artifacts/evidence directory      |
| 2.7     | 2026-02-06 | Normalize evidence paths to var/evidence (canonical)                                                   |
| 2.6     | 2026-02-06 | Refresh policy gate evidence after counts sync                                                         |
| 2.5     | 2026-02-06 | Refresh matrix/integration/allure evidence + normalize to var/evidence                                 |
| 2.4     | 2026-02-06 | Repoint evidence links to var/evidence after layout normalization                                      |
| 2.3     | 2026-02-06 | Normalize evidence paths to var/evidence                                                               |
| 2.2     | 2026-02-06 | Refresh policy gate evidence after doc count update                                                    |
| 2.1     | 2026-02-06 | Refresh policy gate evidence after evidence path update                                                |
| 2.0     | 2026-02-06 | Refresh policy gate evidence after doc count update                                                    |
| 1.9     | 2026-02-06 | Refresh policy gate evidence after BOM cleanup                                                         |
| 1.8     | 2026-02-06 | Normalize evidence paths + refresh policy gate pointer                                                 |
| 1.7     | 2026-02-06 | Refresh full Allure evidence after matrix + integration                                                |
| 1.6     | 2026-02-06 | Refresh policy gate evidence after integration suite                                                   |
| 1.5     | 2026-02-06 | Refresh integration suite evidence after container cleanup                                             |
| 1.4     | 2026-02-06 | Refresh policy gate evidence after matrix run                                                          |
| 1.3     | 2026-02-06 | Normalize evidence paths + refresh policy gate evidence                                                |
| 1.2     | 2026-02-06 | Refresh matrix test evidence after property fix                                                        |
| 1.1     | 2026-02-06 | Refresh policy gate evidence after BOM fix                                                             |
| 1.0     | 2026-02-06 | Refresh data platform examples + full Allure evidence                                                  |
| 0.9     | 2026-02-06 | Refresh policy gate evidence after doc count update                                                    |
| 0.8     | 2026-02-06 | Refresh policy gate evidence after command path update                                                 |
| 0.7     | 2026-02-06 | Refresh policy gate evidence after label changes                                                       |
| 0.6     | 2026-02-06 | Add full Allure evidence for complete test suite                                                       |
| 0.5     | 2026-02-06 | Add Allure, performance checks, and label normalization evidence                                       |
| 0.4     | 2026-02-06 | Add policy gate evidence after doc count refresh                                                       |
| 0.3     | 2026-02-06 | Add integration + data platform example evidence                                                       |
| 0.1     | 2026-02-03 | Add full-picture map + progress ledger                                                                 |

[ref-1]: ../../guides/data-platform/spec-plan-runner.md
[ref-2]: ../../guides/data-platform/README.md#data-platform---overview
