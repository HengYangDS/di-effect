# ADR-035: Orchestration Adapter Contract

- **Decision Makers**: Architecture Committee | Tech Lead
- **Priority**: P2
- **Status**: Accepted
- **Last Updated**: 2026-03-01
- **Decision Date**: 2026-01-26
- **Updated**: 2026-01-26
- **Latest Version**: 1.0
- **Scope**: [di-effect-orchestration](../../../packages/di-effect-orchestration/README.md) / Module / orchestration adapters
- **Constraints**: See [Constraints](#constraints)
- **Reference map**: [ADR Index](../adr-index.md)

> **Boundary Statement**: This ADR defines the extension-level orchestration adapter contract only;
> core runtime semantics and layers remain unchanged.
>
> **Ops Note**: Orchestrator dependencies are optional and lazy; adapters must degrade gracefully
> when dependencies are missing
> ([ADR-025](adr-025-optional-dependencies.md)).
>
> **Release Gate**: See "Acceptance" in [Impact Assessment](#impact-assessment) (if applicable)
>
> **Usage**: Start from invariants and constraints, then map adapter rules; keep core unchanged and
> keep adapters deterministic.

______________________________________________________________________

## Table of Contents

- [Background](#background)
- [Problem Statement](#problem-statement)
- [Constraints](#constraints)
- [Decision](#decision)
- [Rationale](#rationale)
- [Selection Guidance](#selection-guidance)
- [Architecture Boundary](#architecture-boundary)

**Continued**:

- [Impact Assessment](#impact-assessment)
- [Alternatives](#alternatives)
- [References](#references)
- [Appendix](#appendix)
- [Version History](#version-history)

______________________________________________________________________

## Background

Multiple orchestrators must be supported without changing core runtime semantics or forcing heavy
dependencies into the core. A stable adapter contract prevents drift, keeps exports deterministic,
and preserves local execution parity for testability and minimal application code.

The pipeline DSL ([ADR-034](adr-034-pipeline-dsl-specification.md)) defines an orchestrator-neutral
spec; this ADR defines how adapters
translate that spec into orchestrator-native constructs while preserving error boundaries,
observability, and dependency resolution inside task execution.

______________________________________________________________________

## Problem Statement

**Core Question**: What is the minimal, deterministic orchestration adapter contract that preserves
core semantics while enabling multi-orchestrator exports?

### First-Principles Requirements - Invariants

- **Determinism**: The same PipelineSpec yields the same adapter export ordering and identifiers.
- **Parity**: Local Injector execution and orchestrator exports preserve the same dependency and
  error semantics.
- **Extension-only**: No orchestration runtime or vendor dependency in core.

### Functional Requirements

- **Policy precedence**: Step metadata overrides pipeline metadata; adapter defaults apply only when
  metadata is missing.
- **Conflict resolution**: Conflicts follow deterministic rules (e.g., concurrency and timeouts take
  the lower bound).
- **Metadata preservation**: Validation is strict in CI; runtime warns and preserves unknown keys.
- **Audit and ownership**: `audit.*` and `ownership.*` metadata are preserved and exported without
  mutation when present.
- **Validation profile**: Adapters enforce the [ADR-034](adr-034-pipeline-dsl-specification.md)
  profile in CI (base or governance);
  governance requires `audit.sink` and `ownership.team`.
- **Profile selection**: Adapters accept a validation profile (default: base) and CI can override to
  governance.
- **Runtime context normalization**: Standardize run_id, task_id, schedule_time, attempt, and
  upstream_tasks.

**Continued**:

- **Hook emission**: Adapters emit core hook payloads for observability.
- **Optional dependencies**: Orchestrator SDKs are lazy and gated by optional dependency policy.
- **Event run keys**: For event-triggered runs, adapters derive deterministic run keys from event.id
  plus optional partition when provided.

### Assumptions

- PipelineSpec and StepSpec are immutable and serve as adapter inputs.
- Orchestrator runtimes own scheduling and retries; adapters map policy keys only.
- Adapters are configured with a validation profile (base or governance) for CI enforcement.

### Non-Goals

- Implementing orchestration runtimes inside core.
- Adding a custom config parser or DSL language in core.
- Changing core Effect, Result, Computation, or Injector semantics.

### Performance and Stability Targets

**Budget note**: Targets are centralized in [ADR Budget Targets](../../guides/perf/benchmarks.md).
This ADR defines which budgets apply.

______________________________________________________________________

## Constraints

- **Compatibility**: Python 3.6-3.13; CI matrix SSOT in [`tox.ini`](../../../tox.ini) `envlist` (see
  [tox.ini](../../../tox.ini)).
- **Backports**: typing-only backports use `typing_extensions`
  ([ADR-009](adr-009-type-variable-management.md)).
- **Project Standard**: Use
  [`di_effect_compat.attrs.frozen`](../../../packages/di-effect-compat/src/di_effect_compat/attrs.py)
  for value objects; no dataclasses
  ([Guidelines: Context + Rationale (Docs
  Mirror)](../../../rules/guidelines/context_rationale.md#attrs-reduce-boilerplate)).
- **Dependency Versions**: Version ranges and markers are SSOT in
  [pyproject.toml](../../../pyproject.toml).
- **Core boundary**: Core semantics in [ADR-002](adr-002-effect-five-layer.md),
  [ADR-023](adr-023-result-type-definition.md), and
  [ADR-028](adr-028-error-channel-policy.md) remain unchanged.
- **Config boundary**: Config adapters are defined in
  [ADR-021](adr-021-config-dsl-syntax-sugar.md); no custom parser in core.
- **Dependency identity**: Named dependencies use NameKey and Path
  ([ADR-030](adr-030-dependency-key-policy.md)).

**Continued**:

- **Optional dependencies**: Follow [ADR-025](adr-025-optional-dependencies.md); adapters are lazy
  and degrade gracefully.

______________________________________________________________________

## Decision

**Selected Approach**: Define an orchestration adapter contract as a Protocol that consumes the
[ADR-034 pipeline spec](adr-034-pipeline-dsl-specification.md) and produces orchestrator-native
artifacts with deterministic ordering, explicit policy precedence, and parity tests.

### Key Properties Coverage

| Invariant      | How the design guarantees it                                                                                                    |
| -------------- | ------------------------------------------------------------------------------------------------------------------------------- |
| Determinism    | Stable ordering and deterministic export identifiers                                                                            |
| Parity         | Adapter parity tests against local [`Injector`](../../../packages/di-effect-core/src/di_effect_core/injector/core.py) execution |
| Extension-only | Adapters live in extensions; core remains unchanged                                                                             |

### Key Object Mapping - SSOT

| Component            | Data Structure                                                                                      | Rationale                                   |
| -------------------- | --------------------------------------------------------------------------------------------------- | ------------------------------------------- |
| OrchestrationAdapter | Protocol                                                                                            | Small, testable adapter surface             |
| AdapterContext       | [`di_effect_compat.attrs.frozen`](../../../packages/di-effect-compat/src/di_effect_compat/attrs.py) | Immutable runtime context                   |
| ExportArtifact       | Mapping[str, object]                                                                                | Orchestrator-neutral export summary         |
| ValidationProfile    | str                                                                                                 | CI enforcement profile (base or governance) |

**Notes**:

- Adapters must not mutate the
  [ADR-034 pipeline spec](adr-034-pipeline-dsl-specification.md).
- Policy precedence is enforced in adapter logic, not in core.
- Metadata key validation follows the policy registry
  ([`di_effect_data/pkgdata/policy/registry.toml`](../../../packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.toml)) as the SSOT; CI enforces policy registry lint
  (strict), runtime warns and preserves unknown keys; [Policy DSL - Metadata
  Keys](../../guides/data-platform/appendix.md#policy-dsl---metadata-keys) is the documentation
  mirror; optional JSON exports are derived from the registry when present.
- Audit and ownership metadata are passed through unchanged to support governance and SLO auditing.
- Validation profile enforcement: governance profile requires `audit.sink` and `ownership.team` in
  CI.
- Default validation profile is base; governance is enabled by adapter or CI configuration when
  required.
- AdapterContext normalizes run_id, task_id, schedule_time, attempt, and upstream_tasks.

**Continued**:

- Event-triggered exports derive deterministic run keys from event.id plus optional partition.

### Contract Clarifications - Adapter

- **Profile selection**: Profile selection order is explicit adapter config > CI configuration >
  default base.
- **Strictness boundary**: CI uses strict validation; runtime warns and preserves unknown keys.
- **Parity definition**: Parity means identical Result/exception boundaries, dependency resolution
  order, and metadata mapping between local Injector runs and adapter exports.
- **Deterministic export ordering**: Export ordering must be stable; when multiple valid orders
  exist, use deterministic tie-breakers (e.g., step name + edge order).
- **Runtime context**: AdapterContext values are normalized to stable strings (for example ISO-8601
  timestamps) and must not be invented when missing.
- **Conflict rules**: Conflict resolution follows the guide's Policy Conflict Resolution appendix;
  adapters must not invent new precedence.

______________________________________________________________________

## Rationale

### Orchestrator-specific ad hoc adapters

- **Strengths**: Quick to ship for one orchestrator.
- **Constraints**: Drift, inconsistent policy handling, and no parity guarantees.

### Standardized adapter contract - Selected

- **Strengths**: Deterministic export ordering, consistent policy mapping, portable tests.
- **Constraints**: Requires adapter discipline and upfront contract definition.

______________________________________________________________________

## Selection Guidance

### Decision Tree

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 Start([Need orches]) --> Q1{Multi-orch?}
 Q1 -->|Yes| A1[Adapter contract]
 Q1 -->|No| Q2{Local only?}
 Q2 -->|Yes| A2[Local PipelineSpec]
 Q2 -->|No| A3[Re-evaluate]
 classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef decision fill:#fff7ed,stroke:#f59e0b,stroke-width:2px,color:#7c2d12
 classDef terminal fill:#eef2ff,stroke:#6366f1,stroke-width:2px,color:#111827
 class A1,A2,A3 step
 class Q1,Q2 decision
 class Start terminal
```

### Derivation Steps - From Invariants to Design

1. Determinism invariant -> stable export ordering and identifiers.
1. Parity invariant -> parity tests against local Injector behavior.
1. Extension-only invariant -> adapter package outside core.

______________________________________________________________________

## Architecture Boundary

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph Ext["Ext"]
 direction TB
 Spec["PipelineSpec"]:::boundary
 Adapter["OrchAdapter"]:::boundary
 Spec --> Adapter
 end
 subgraph Core["Core runtime"]
 direction TB
 Inj["Injector/Async"]:::core
 end
 subgraph Orch["Orchestrators"]
 direction TB
 AF["Airflow"]:::user
 DG["Dagster"]:::user
 PF["Prefect"]:::user
 DS["DolphinScheduler"]:::user
 end
 Adapter --> AF
 Adapter --> DG
 Adapter --> PF
 Adapter --> DS
 Spec --> Inj
 classDef core fill:#ffffff,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef boundary fill:#eef2ff,stroke:#6366f1,stroke-width:2px,color:#111827
 classDef user fill:#f1f5f9,stroke:#64748b,stroke-width:2px,color:#0f172a
```

**Isolation Mechanism**: Adapters translate PipelineSpec to orchestrator-native objects; core
remains the only runtime engine.

______________________________________________________________________

## Impact Assessment

### Advantages

- **Deterministic export ordering**: Reproducible adapter output and stable identifiers.
- **Testability**: Parity tests ensure local Injector behavior matches orchestration runs.
- **Minimal application code**: Application steps remain simple functions with DI annotations.

### Risks and Mitigations

| Risk             | Impact                                      | Level  | Mitigation                                 |
| ---------------- | ------------------------------------------- | ------ | ------------------------------------------ |
| Adapter drift    | Inconsistent semantics across orchestrators | Medium | Contract tests and parity suites           |
| Policy mismatch  | Unexpected runtime behavior                 | Medium | Explicit precedence and conflict rules     |
| Vendor API churn | Adapter breakage                            | Medium | Versioned adapters and compatibility tests |

### Performance Conclusion

No performance checks yet. Targets are defined in "Performance and Stability Targets" and enforced
at implementation stage.

**Acceptance**: Implementation stage only.

See [Acceptance Gates - Executable
Checklist](../../guides/data-platform/adapters.md#acceptance-gates---executable-checklist) for the
canonical checklist.

1. Deterministic export ordering tests pass for at least one orchestrator adapter.
1. Parity tests pass (local Injector vs orchestrator export).
1. Metadata validation runs in CI with strict mode; runtime warns and preserves unknown keys.
1. Governance profile in CI requires `audit.sink` and `ownership.team`.
1. Policy registry lint passes ([SSOT-11](../../guides/reference/runbook-registry.md)).
1. Event-triggered exports use deterministic run keys derived from event.id plus optional partition.

______________________________________________________________________

## Alternatives

| Option                            | Assessment               | Conclusion  |
| --------------------------------- | ------------------------ | ----------- |
| Per-orchestrator ad hoc contracts | Fast but inconsistent    | Not adopted |
| Core-owned orchestration runtime  | Violates core minimality | Not adopted |

______________________________________________________________________

## References

- [ADR-034](adr-034-pipeline-dsl-specification.md): Pipeline DSL Specification
- [ADR-025](adr-025-optional-dependencies.md): Optional Dependencies
- [ADR-027](adr-027-hook-contracts.md): Hook Contracts and Event Taxonomy
- [ADR-028](adr-028-error-channel-policy.md): Error Channel Policy
- [ADR-030](adr-030-dependency-key-policy.md): Dependency Key Policy
- [ADR-021](adr-021-config-dsl-syntax-sugar.md): Configuration Adapter and Syntax Sugar Specification
- [ADR-020](adr-020-enterprise-architecture.md): Enterprise Architecture

______________________________________________________________________

## Appendix

### Minimal Adapter Protocol - Illustrative Only

```python
from typing import Mapping, Optional, Tuple
from typing_extensions import Protocol
from di_effect_compat.attrs import frozen


@frozen
class PipelineSpec:
    name: str
    steps: Tuple[str, ...] = ()


@frozen
class AdapterContext:
    run_id: Optional[str] = None
    task_id: Optional[str] = None
    schedule_time: Optional[str] = None
    attempt: int = 1
    upstream_tasks: Tuple[str, ...] = ()


class OrchestrationAdapter(Protocol):
    def validate(self, spec: "PipelineSpec", strict: bool = True) -> list:
        raise NotImplementedError("OrchestrationAdapter.validate must be implemented")

    def export(
        self, spec: "PipelineSpec", context: Optional[AdapterContext] = None
    ) -> Mapping[str, object]:
        raise NotImplementedError("OrchestrationAdapter.export must be implemented")
```

### Policy Precedence Rules - Minimum Contract

1. Step metadata overrides pipeline metadata for the same key.
1. Adapter defaults apply only when metadata is missing.
1. Conflicts are resolved deterministically (lower of limits, fail-fast on incompatible triggers).

______________________________________________________________________

## Version History

| Version | Date       | Change          |
| ------- | ---------- | --------------- |
| 1.0     | 2026-01-26 | Initial version |
