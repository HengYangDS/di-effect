---
id: ADR-003-effect-standardization
kind: ADR
status: accepted
owner: architecture-committee
date: 2026-01-21
decision_version: 2.3
decision_changed: 2026-02-28
record_reviewed: 2026-05-13
summary: Core Effect Type Standardization
supersedes:
superseded_by:
links:
---

# ADR-003: Core Effect Type Standardization

- **Decision Makers**: Architecture Committee | Tech Lead
- **Priority**: P1
- **Status**: Accepted
- **Decision Date**: 2026-01-21
- **Decision Version**: 2.3
- **Decision Change Date**: 2026-02-28
- **Record Review Date**: 2026-05-13
- **Scope**: [di-effect-core](../../../../packages/di-effect-core/README.md) / Core
- **Constraints**: See [Constraints](#constraints)
- **Reference map**: [ADR Index](../adr-index.md)

> **Boundary Statement**: This ADR defines the core Effect type set for 1.x; Result and Effect are
> the only FP abstractions in core; Computation is a policy wrapper; user abstractions are out of
> scope; it applies to [di-effect-core](../../../../packages/di-effect-core/README.md).
>
> **Ops Note**: Layering and Result semantics are SSOT in [ADR-002](adr-002-effect-five-layer.md)
> and [ADR-023](adr-023-result-type-definition.md).
>
> **Release Gate**: See "Acceptance" in [Impact Assessment](#impact-assessment) (if applicable)
>
> **Usage**: Keep the core type set minimal and stable; advanced types belong to extensions.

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

Python ecosystems offer many effect variants (IO, State, Reader). In a DI-driven FP kernel, too many
core types increase learning cost and maintenance burden.

A standardized, minimal core type set keeps the 1.x surface area stable while preserving room for
extension in 2.x or user space.

---

## Problem Statement

**Core Question**: Which Effect types should be included in the 1.x core, and which should be
deferred or externalized?

### First-Principles Requirements - Invariants

- **Minimality**: The core type set must be small enough to be learnable and testable.
- **Semantic completeness**: Core types must cover DI composition, error handling, and extension
  hooks.

### Functional Requirements

- **Common coverage**: Support dependency injection, error handling, and deferred computation.
- **Simplicity**: Avoid type proliferation in core.
- **Evolution**: Allow additional types in 2.x without breaking core contracts.
- **Dependency reuse**: Use existing libraries for helpers (toolz/funcy) in extensions, not new core
  types.

### Assumptions

- **Stable 1.x surface**: The core type set stays fixed for 1.x; expansions occur via extensions or
  2.x.
- **Typed consumers**: Framework users run type checkers (mypy) and benefit from stable type shapes.
- **Extension ecosystem**: IO/State/Reader variants are implemented outside core using existing FP
  helpers.

### Non-Goals

- **Full effect algebra**: Specialized effect types do not belong in 1.x core.
- **Runtime law enforcement**: Functor/Monad laws are not checked at runtime in core.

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
- **Project Standard**: Use [`attrs.frozen`][external-api] for simple value objects; no dataclasses
  ([Guidelines: Context + Rationale (Docs
  Mirror)][policy-context-rationale-attrs-reduce-boilerplate]).
- **Layering**: Architecture boundaries are defined in [ADR-002](adr-002-effect-five-layer.md).
- **TypeVar Policy**: Core type variables follow [ADR-009](adr-009-type-variable-management.md).
- **Result Semantics**: Result is defined in [ADR-023](adr-023-result-type-definition.md).
- **Dependency Versions**: Version ranges SSOT in [pyproject.toml](../../../../pyproject.toml) and
  lock files.

**Continued**:

- **Dependency reuse**: Prefer stdlib and admitted packages listed in
  [`pyproject.toml`](../../../../pyproject.toml); avoid bespoke core abstractions.
- **SSOT**: Compatibility and dependency policy are referenced here, not duplicated.

---

## Decision

**Selected Approach**: The 1.x core provides exactly three types: Result, Effect, and Computation.
Result and Effect are the only FP abstractions in core; Computation is a policy wrapper over Effect.

### Key Object Mapping - SSOT

| Type                 | Layer   | Role                                  |
| -------------------- | ------- | ------------------------------------- |
| Result[E, T]         | Layer 0 | Error-as-data and explicit boundaries |
| Effect[R, E, T]      | Layer 1 | Pure functional composition           |
| Computation[R, E, T] | Layer 2 | Metadata, policies, and hooks         |

**Notes**:

- Result and Effect are the only FP abstractions in core; Computation carries metadata and policies.
- IO/State/Reader variants are not part of the core type set and should be implemented in extensions
  or user code.

---

## Rationale

### Full Effect Library

- **Strengths**: Broad expressiveness, rich algebra.
- **Constraints**: High complexity, toolchain burden, and increased maintenance.

### Minimal Core Set - Selected

- **Strengths**: Clear semantics, lower cognitive cost, stable API.
- **Constraints**: Specialized effects require user-level extensions.

---

## Selection Guidance

1. Need error/value modeling -> use Result.
1. Need pure composition -> use Effect.
1. Need metadata, hooks, or policy -> use Computation.
1. Need IO/State style abstractions -> implement externally in extensions or defer to 2.x; use
   existing libraries when possible.

### Derivation Steps - From Invariants to Design

1. Minimality invariant -> limit core to Result/Effect/Computation.
1. Evolution requirement -> move specialized effects to extensions.

---

## Architecture Boundary

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph Core["Core type set"]
 direction TB
 R["Result[E, T]"]:::core
 E["Effect[R, E, T]"]:::core
 C["Computation[R,E,T]"]:::core
 R --> E --> C
 end
 subgraph User["User"]
 direction TB
 U1["IO/State/Reader"]:::user
 U2["Domain effects"]:::user
 end
 Core --> User
 classDef core fill:#ffffff,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef user fill:#f1f5f9,stroke:#64748b,stroke-width:2px,color:#0f172a
```

**Isolation Mechanism**: Core types are fixed; specialized effects live outside the core;
Computation remains a core policy wrapper rather than an FP abstraction.

---

## Impact Assessment

### Advantages

- **Lower learning cost**: Small, consistent type set.
- **Maintainability**: Test surface is controlled.
- **Clear evolution**: Additional types can be considered in 2.x without breaking 1.x.

### Risks and Mitigations

| Risk                          | Impact                 | Level  | Mitigation                              |
| ----------------------------- | ---------------------- | ------ | --------------------------------------- |
| Advanced abstractions missing | Reduced expressiveness | Medium | Provide extension guidance and patterns |
| Duplicate combinators         | Some reuse loss        | Low    | Protocol-based combinators on demand    |

---

## Alternatives

| Option                   | Assessment                      | Conclusion  |
| ------------------------ | ------------------------------- | ----------- |
| Full effect type catalog | High complexity and maintenance | Not adopted |
| User-only types          | No standard semantics for core  | Not adopted |

---

## References

- **[ADR-002](adr-002-effect-five-layer.md)**: Five-layer effect architecture
- **[ADR-009](adr-009-type-variable-management.md)**: TypeVar management
- **[ADR-017](adr-017-hkt-simulation.md)**: HKT simulation (rejected)
- **[ADR-023](adr-023-result-type-definition.md)**: Result type definition
- **[ADR-027](adr-027-hook-contracts.md)**: Hook contracts and event taxonomy

---

## Appendix

### Design Prototypes - Representative Examples

#### Minimal Type Set Sketch - Illustrative Only

```python
from typing import Callable, Generic, TypeVar
from attrs import frozen, field
from di_effect_core.runtime.maps.backend import map_backend
from di_effect_core.runtime.maps.backend import MapBackend

from di_effect_core.types import R, E, T
from di_effect_core.result.base import Result

U = TypeVar("U")


@frozen(slots=True)
class Effect(Generic[R, E, T]):
    run: Callable[[R], Result[E, T]]

    def map(self, f: Callable[[T], U]) -> "Effect[R, E, U]":
        def _run(env: R) -> Result[E, U]:
            return self.run(env).map(f)

        return Effect(_run)


@frozen(slots=True)
class Computation(Generic[R, E, T]):
    effect: Effect[R, E, T]
    metadata: MapBackend[str, object] = field(factory=map_backend)


def run_computation(env: R, comp: "Computation[R, E, T]") -> Result[E, T]:
    return comp.effect.run(env)
```

Notes:

- Result is defined in [ADR-023](adr-023-result-type-definition.md); Effect and Computation are the
  only core types.
- Extensions add helpers but do not introduce new core types.

#### Extension Helper Sketch - Illustrative Only

```python
from typing import Any
from toolz import compose


def pipe_effect(effect: Any, *fns: Any) -> Any:
    return effect.map(compose(*reversed(fns)))
```

Notes:

- Extensions reuse mature FP helpers (toolz/funcy) instead of creating new core types.

---

## Decision Change Ledger

| Version | Date       | Change Class | Authority Delta                                 | Impact                                                             | Evidence                                                                |
| ------- | ---------- | ------------ | ----------------------------------------------- | ------------------------------------------------------------------ | ----------------------------------------------------------------------- |
| 2.3     | 2026-02-28 | Amended      | Doc maintenance: update Result import paths.    | Changes active ruling while preserving the decision identity.      | [References](#references) + [Decision](#decision)                       |
| 2.2     | 2026-01-26 | Amended      | Centralize ADR budget targets in BENCHMARK_SPEC | Changes active ruling while preserving the decision identity.      | [Performance and Stability Targets](#performance-and-stability-targets) |
| 1.0     | 2026-01-21 | Accepted     | Initial core type set                           | Establishes initial architecture authority for the declared scope. | [Problem Statement](#problem-statement) + [Decision](#decision)         |

[config-python-portability-authority-config]: ../../../../.config/tooling/repo/python_portability_authority.toml
[external-api]: https://www.attrs.org/en/stable/api.html
[policy-context-rationale-attrs-reduce-boilerplate]: ../../../../rules/guidelines/decision/context-rationale.md#attrs-reduce-boilerplate
