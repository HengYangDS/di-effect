---
id: ADR-002-effect-five-layer
kind: ADR
status: accepted
owner: architecture-committee
date: 2026-01-21
decision_version: 3.5
decision_changed: 2026-02-28
record_reviewed: 2026-05-13
summary: Five-Layer Effect Architecture
supersedes:
superseded_by:
links:
---

# ADR-002: Five-Layer Effect Architecture

- **Decision Makers**: Architecture Committee | Tech Lead
- **Priority**: P0
- **Status**: Accepted
- **Decision Date**: 2026-01-21
- **Decision Version**: 3.5
- **Decision Change Date**: 2026-02-28
- **Record Review Date**: 2026-05-13
- **Scope**: [di-effect-core](../../../../packages/di-effect-core/README.md) / Core
- **Constraints**: See [Constraints](#constraints)
- **Reference map**: [ADR Index](../adr-index.md)

> **Boundary Statement**: This ADR defines the layered architecture from type foundation to runtime
> execution; business code and plugins are out of scope; it applies to
> [di-effect-core](../../../../packages/di-effect-core/README.md).
>
> **Ops Note**: Type and data structure SSOTs live in [ADR-001](adr-001-immutability.md),
> [ADR-009](adr-009-type-variable-management.md), and [ADR-023](adr-023-result-type-definition.md).
>
> **Release Gate**: See "Acceptance" in [Impact Assessment](#impact-assessment) (if applicable)
>
> **Usage**: Start from invariants, then apply constraints and layering rules.

---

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
- [Decision Change Ledger](#decision-change-ledger)

---

## Background

di-effect-core must balance formal FP semantics with enterprise extension needs. A single-layer
design blends computation, dependency management, and runtime concerns, while excessive
decomposition increases cognitive overhead.

A stable layered architecture is required to ensure long-term evolution, clear ownership, and
testable boundaries over a 10-year horizon.

---

## Problem Statement

**Core Question**: How should the framework structure its core layers to preserve FP semantics while
enabling enterprise-grade extension and runtime orchestration?

### First-Principles Requirements - Invariants

- **Semantic separation**: Pure composition must not depend on runtime execution or DI state.
- **Boundary clarity**: Each layer has a single responsibility and no cyclic dependency.
- **Deterministic composition**: Composition semantics are stable regardless of runtime
  configuration.

### Functional Requirements

- **Layered responsibilities**: Computation semantics, dependency management, and runtime execution
  are isolated.
- **Type alignment**: R/E/T semantics are consistent with
  [ADR-009](adr-009-type-variable-management.md) and [ADR-023](adr-023-result-type-definition.md).
- **Extension safety**: Observability and policy hooks do not pollute core composition.
- **Testability**: Each layer can be tested independently.
- **Evolution**: Layer boundaries remain stable across major versions.
- **Runtime isolation**: Layer 3/4 respects Scope version binding and retention policy
  ([ADR-001](adr-001-immutability.md), [ADR-005](adr-005-scope-abstraction.md)).
- **Minimal app workflow**: Register -> resolve/run -> handle Result or framework exceptions without
  extensions.

**Continued**:

- **Surface discipline**: The default path uses Registry/Injector only; optional features remain
  outside core flows.
- **Dependency reuse**: Hooks and metadata reuse existing packages (pluggy, attrs via `attrs`,
  pyrsistent) rather than custom frameworks.
- **No duplication**: Layer 3/4 reuse registry/graph/Scope components instead of parallel runtime
  stacks.

### Assumptions

- **Enterprise scale**: Multiple teams and long-lived deployments require strict boundaries.

### Non-Goals

- **Business-layer enforcement**: User architectures are not constrained by this layering.
- **Additional core effect types**: Type expansion is handled in
  [ADR-003](adr-003-effect-standardization.md).

### Performance and Stability Targets

**Budget note**: Targets are centralized in
[ADR Budget Targets](../../../guides/perf/benchmarks.md). This ADR defines which budgets apply.

---

## Constraints

- **Compatibility**: Python 3.12 runtime floor; Python 3.13/3.14 portability lanes in
  [Python portability authority][config-python-portability-authority-config]; CI matrices and
  [tox.ini](../../../../tox.ini) are projections.
- **Typing portability**: Use stdlib typing surfaces directly; future typing-backport use requires a
  new governed Python portability contract; runtime backport wrappers are retired.
- **Project Standard**: Follow
  [Guidelines: Context + Rationale (Docs
  Mirror)][policy-context-rationale-attrs-reduce-boilerplate];
  use [`attrs.frozen`][external-api] for simple value objects; no dataclasses.
- **Immutability**: Core data structures follow [ADR-001](adr-001-immutability.md).
- **TypeVar Policy**: Core type variables follow [ADR-009](adr-009-type-variable-management.md).
- **Result Semantics**: Result is defined in [ADR-023](adr-023-result-type-definition.md).
- **Dependency Versions**: Version ranges are SSOT in [pyproject.toml](../../../../pyproject.toml)
  and lock files.

**Continued**:

- **Dependency reuse**: Prefer stdlib and admitted packages listed in
  [`pyproject.toml`](../../../../pyproject.toml); avoid bespoke core frameworks.
- **SSOT**: Compatibility and dependency policy are referenced here, not duplicated.

---

## Decision

**Selected Approach**: Five-layer architecture (Layer 0-4) with strict responsibility separation.

### Key Properties Coverage

| Invariant                 | How the design guarantees it                            |
| ------------------------- | ------------------------------------------------------- |
| Semantic separation       | Layer 0-2 define composition only; runtime is Layer 3-4 |
| Boundary clarity          | Each layer maps to a single responsibility              |
| Deterministic composition | Composition does not depend on runtime execution        |

### Key Object Mapping - SSOT

| Layer   | Responsibility        | Core Components           |
| ------- | --------------------- | ------------------------- |
| Layer 0 | Type foundation       | Result[E, T]              |
| Layer 1 | Effect composition    | Effect[R, E, T]           |
| Layer 2 | Policy wrapper        | Computation[R, E, T]      |
| Layer 3 | Dependency management | Registry, Provider, Scope |
| Layer 4 | Runtime execution     | Injector                  |

**Notes**:

- Functor/Monad laws are Layer 1 capabilities, not a separate layer.
- Core type set is defined in [ADR-003](adr-003-effect-standardization.md); this table is a layering
  view only.
- Computation hosts metadata and policy hooks, but does not execute.
- Runtime orchestration remains isolated from pure composition.
- Runtime layers enforce Scope version binding and avoid mixed-version instances.

---

## Rationale

### Single-Layer Core

- **Strengths**: Fewer concepts to learn.
- **Constraints**: Coupling of semantics and runtime leads to harder testing and extension.

### Five-Layer Architecture - Selected

- **Strengths**: Clear boundaries, stable semantics, and isolated extension points.
- **Constraints**: Higher initial learning cost, mitigated by documentation and examples.

### Effect vs Computation: Structural vs Nominal Dependencies

- `Effect[R, E, T]` allows structural `R` (Protocols, Tuples, unions), which is ideal for static
  composition and type checking.
- The DI registry resolves nominal classes at runtime; it cannot resolve arbitrary structural types.
- `Computation.dep` enumerates concrete classes to bridge this gap, keeping runtime resolution
  deterministic while preserving type-level expressiveness.

---

## Selection Guidance

### Decision Tree

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 Start([Need assessment]) --> Q1{Need error/value?}
 Q1 -->|Yes| L0[Layer 0: Result]
 Q1 -->|No| Q2{Need composition?}
 Q2 -->|Yes| L1[Layer 1: Effect]
 Q2 -->|No| Q3{Need metadata?}
 Q3 -->|Yes| L2[Layer 2: Comp]
 Q3 -->|No| Q4{Need lifecycle?}
 Q4 -->|Yes| L3[Layer 3: Deps]
 Q4 -->|No| L4[Layer 4: Injector]
 classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef decision fill:#fff7ed,stroke:#f59e0b,stroke-width:2px,color:#7c2d12
 classDef terminal fill:#eef2ff,stroke:#6366f1,stroke-width:2px,color:#111827
 class L0,L1,L2,L3,L4 step
 class Q1,Q2,Q3,Q4 decision
 class Start terminal
```

### Derivation Steps - From Invariants to Design

1. Semantic separation -> Layer 0-2 exclude runtime concerns.
1. Extension safety -> Layer 2 isolates metadata and policies.
1. Runtime orchestration -> Layer 3-4 manage dependencies and execution.

---

## Architecture Boundary

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph Core["Core"]
 direction TB
 L0["Layer 0: Result"]:::core
 L1["Layer 1: Effect"]:::core
 L2["Layer 2: Comp"]:::core
 L0 --> L1 --> L2
 end
 subgraph Runtime["Runtime layers"]
 direction TB
 L3["Layer 3: Deps"]:::boundary
 L4["Layer 4: Injector"]:::boundary
 L3 --> L4
 end
 subgraph User["User layer"]
 direction TB
 U1["Business logic"]:::user
 U2["Plugins"]:::user
 end
 Core --> Runtime --> User
 classDef core fill:#ffffff,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef boundary fill:#eef2ff,stroke:#6366f1,stroke-width:2px,color:#111827
 classDef user fill:#f1f5f9,stroke:#64748b,stroke-width:2px,color:#0f172a
```

**Isolation Mechanism**: Core layers define semantics only; runtime layers execute them; user code
remains unconstrained.

---

## Impact Assessment

### Advantages

- **Clear responsibilities**: Less coupling between semantics and runtime.
- **Testability**: Layers can be validated independently.
- **Evolvability**: New features can target Layer 2 or 4 without breaking core semantics.

### Risks and Mitigations

| Risk                 | Impact             | Level  | Mitigation                                 |
| -------------------- | ------------------ | ------ | ------------------------------------------ |
| Higher learning cost | Slower onboarding  | Medium | Provide layered examples and documentation |
| Boundary misuse      | Semantic drift     | Medium | Review checklist and ADR cross-references  |
| Over-engineering     | Excess abstraction | Low    | Rule of Three for new abstractions         |

**Acceptance**: Implementation stage only.

1. Public type signatures match [ADR-009](adr-009-type-variable-management.md) and
   [ADR-023](adr-023-result-type-definition.md).
1. Computation extensions do not alter Effect semantics.
1. Core examples cover Layer 0-4 minimal paths.

---

## Alternatives

| Option                        | Assessment                                | Conclusion  |
| ----------------------------- | ----------------------------------------- | ----------- |
| Single-layer core             | Simple but tightly coupled                | Not adopted |
| Three-layer model             | Lower learning cost but weaker boundaries | Not adopted |
| Business-layered architecture | Out of scope for core framework           | Not adopted |

---

## References

- **[ADR-001](adr-001-immutability.md)**: Immutability for core data structures
- **[ADR-003](adr-003-effect-standardization.md)**: Effect standardization
- **[ADR-004](adr-004-di-run-return.md)**: Injector.run return type
- **[ADR-009](adr-009-type-variable-management.md)**: TypeVar management
- **[ADR-011](adr-011-observability-strategy.md)**: Observability strategy
- **[ADR-027](adr-027-hook-contracts.md)**: Hook contracts and event taxonomy
- **[ADR-013](adr-013-progressive-compilation.md)**: Progressive compilation

**Continued**:

- **[ADR-022](adr-022-operator-overloading.md)**: Operator overloading and laws
- **[ADR-023](adr-023-result-type-definition.md)**: Result type definition

---

## Appendix

### Design Prototypes - Representative Examples

#### Layering Sketch - Illustrative Only

```python
from typing import Any


class Effect:
    def __init__(self, run: Any) -> None:
        self._run = run


class Computation:
    def __init__(self, effect: Any, metadata: Any = None, hooks: Any = None) -> None:
        self.effect = effect
        self.metadata = metadata or {}
        self.hooks = hooks or []
```

#### Layer Interaction Sketch - Illustrative Only

```python
from di_effect_core.computation.core import Computation

from di_effect_core.runtime.effect import Effect
from di_effect_core.injector.variants.core import Injector
from di_effect_core.result.base import Result


def make_effect() -> Effect[dict, Exception, int]:
    return Effect(lambda env: Result.success(env["value"] + 1))


comp = Computation(effect=make_effect(), metadata={"tag": "demo"})
injector = Injector()
result = injector.run(comp, value=1)
```

Notes:

- Layers remain explicit: Effect defines semantics, Computation adds metadata, Injector executes.
- Runtime components are reused (no parallel stacks).

---

## Decision Change Ledger

| Version | Date       | Change Class | Authority Delta                                 | Impact                                                             | Evidence                                                                |
| ------- | ---------- | ------------ | ----------------------------------------------- | ------------------------------------------------------------------ | ----------------------------------------------------------------------- |
| 3.5     | 2026-02-28 | Amended      | Doc maintenance: update Result import paths.    | Changes active ruling while preserving the decision identity.      | [References](#references) + [Decision](#decision)                       |
| 3.4     | 2026-01-26 | Amended      | Centralize ADR budget targets in BENCHMARK_SPEC | Changes active ruling while preserving the decision identity.      | [Performance and Stability Targets](#performance-and-stability-targets) |
| 1.0     | 2026-01-21 | Accepted     | Initial three-layer concept                     | Establishes initial architecture authority for the declared scope. | [Problem Statement](#problem-statement) + [Decision](#decision)         |

[config-python-portability-authority-config]: ../../../../.config/tooling/repo/python_portability_authority.toml
[external-api]: https://www.attrs.org/en/stable/api.html
[policy-context-rationale-attrs-reduce-boilerplate]: ../../../../rules/guidelines/decision/context-rationale.md#attrs-reduce-boilerplate
