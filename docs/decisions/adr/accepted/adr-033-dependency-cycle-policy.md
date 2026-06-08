---
id: ADR-033-dependency-cycle-policy
kind: ADR
status: accepted
owner: architecture-committee
date: 2026-01-26
decision_version: 1.0
decision_changed: 2026-01-26
record_reviewed: 2026-05-13
summary: Dependency Cycle Policy
supersedes:
superseded_by:
links:
---

# ADR-033: Dependency Cycle Policy

- **Decision Makers**: Architecture Committee | Tech Lead
- **Priority**: P0
- **Status**: Accepted
- **Decision Date**: 2026-01-26
- **Decision Version**: 1.0
- **Decision Change Date**: 2026-01-26
- **Record Review Date**: 2026-05-13
- **Scope**: [di-effect-core](../../../../packages/di-effect-core/README.md) / Core / dependency
  graph
- **Constraints**: See [Constraints](#constraints)
- **Reference map**: [ADR Index](../adr-index.md)

> **Boundary Statement**: This ADR defines how dependency cycles are detected and handled; it does
> not alter dependency graph export formats.
>
> **Ops Note**: Error payloads follow [ADR-007](adr-007-exceptions-implementation.md) and
> [ADR-028](adr-028-error-channel-policy.md); DepKey identity is defined in
> [ADR-030](adr-030-dependency-key-policy.md).
>
> **Release Gate**: See "Acceptance" in [Impact Assessment](#impact-assessment) (if applicable)
>
> **Usage**: Cycles are framework errors unless explicitly broken by
> [`Lazy`](../../../../packages/di-effect-core/src/di_effect_core/runtime/lazy.py) edges.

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

Dependency cycles create non-terminating resolution paths and unpredictable initialization order. In
an enterprise DI system, cycle handling must be deterministic, explicit, and observable.

Explicit lazy dependencies can break cycles safely when the dependency is truly optional at
construction time. The framework must distinguish between strong and lazy edges to preserve
correctness.

---

## Problem Statement

**Core Question**: How should di-effect-core detect and handle dependency cycles while allowing
explicit lazy breaks?

### First-Principles Requirements - Invariants

- **Determinism**: Cycle detection results must be stable across runs.
- **Explicit breaks**: Cycles are only allowed when explicitly marked as lazy.

### Functional Requirements

- Detect cycles during plan compilation or graph validation.
- Raise a framework error containing the cycle path and key metadata.
- Provide a Lazy dependency wrapper that breaks cycles explicitly.
- Ensure lazy resolution has a guard against re-entrant resolution.
- Emit observability hooks with cycle diagnostics.

### Assumptions

- Dependency graphs use DepKey identity ([ADR-030](adr-030-dependency-key-policy.md)).
- stdlib `graphlib` provides deterministic cycle detection.
- Lazy dependencies are declared explicitly by the provider signature or registration.

### Non-Goals

- Automatic cycle resolution or silent fallback.
- Heuristic detection based on runtime exceptions.
- Cycle handling that differs between sync and async resolution.

### Performance and Stability Targets

**Budget note**: Targets are centralized in
[ADR Budget Targets](../../../guides/perf/benchmarks.md). This ADR defines which budgets apply.

---

## Constraints

- **Compatibility**: Python 3.12 runtime floor; Python 3.13/3.14 portability lanes in
  [Python portability authority][config-python-portability-authority-config]; CI matrices and
  [tox.ini](../../../../tox.ini) are projections.
- **Graph runtime**: Use Python 3.12 stdlib `graphlib`; do not add graphlib backport wrappers.
- **DepKey identity**: Dependency identity uses DepKey wrappers
  ([ADR-030](adr-030-dependency-key-policy.md)).
- **Error policy**: Dependency cycles are framework errors
  ([ADR-028](adr-028-error-channel-policy.md)).
- **Exceptions**: Use core exception types for cycle errors
  ([ADR-007](adr-007-exceptions-implementation.md)).
- **Immutability**: Graph structures are immutable ([ADR-001](adr-001-immutability.md)).
- **Project Standard**: Use [`attrs.frozen`][external-api] for simple value objects; no dataclasses
  ([Guidelines: Context + Rationale (Docs
  Mirror)][policy-context-rationale-attrs-reduce-boilerplate]).

**Continued**:

- **Dependency Versions**: Version ranges are owned by [pyproject.toml](../../../../pyproject.toml).
- **Dependency reuse**: Prefer stdlib graph algorithms and `lazy-object-proxy` where a Lazy proxy is
  required; avoid bespoke graph algorithms.
- **Authority**: Compatibility and dependency policy are referenced here, not duplicated.

---

## Decision

**Selected Approach**: Treat strong-edge cycles as errors; allow explicit lazy edges to break cycles
with runtime guards.

### Key Properties Coverage

| Invariant       | How the design guarantees it                  |
| --------------- | --------------------------------------------- |
| Determinism     | graphlib-based detection with stable ordering |
| Explicit breaks | Lazy edges are required to break cycles       |

### Key Object Mapping - Authority

| Component    | Data Structure                                                                                                                                                      | Rationale                  |
| ------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------- |
| Strong edge  | [`DepKey`](../../../../packages/di-effect-core/src/di_effect_core/keys/core.py) -> [`DepKey`](../../../../packages/di-effect-core/src/di_effect_core/keys/core.py)  | Required dependency        |
| Lazy edge    | [`DepKey`](../../../../packages/di-effect-core/src/di_effect_core/keys/core.py) -> [`Lazy`](../../../../packages/di-effect-core/src/di_effect_core/runtime/lazy.py) | Explicit cycle break       |
| Cycle error  | [`DependencyCycleError`](../../../../packages/di-effect-core/src/di_effect_core/exceptions/resolution/cycle.py)                                                     | Structured diagnostics     |
| Cycle report | Ordered [`DepKey`](../../../../packages/di-effect-core/src/di_effect_core/keys/core.py) sequence                                                                    | Stable, ordered cycle path |

**Notes**:

- Cycle detection runs on the strong-edge graph only.
- Lazy edges are removed from cycle detection but are guarded at runtime.
- If [`Lazy`](../../../../packages/di-effect-core/src/di_effect_core/runtime/lazy.py) resolution
  re-enters a resolving key, raise [`DependencyCycleError`][implementation-cycle-implementation]
  with a lazy marker.

---

## Rationale

### Allow Cycles by Default

- **Strengths**: Flexible for some patterns.
- **Constraints**: Non-deterministic initialization and hard-to-debug failures.

### Hard Reject All Cycles

- **Strengths**: Simple and safe.
- **Constraints**: Blocks valid lazy dependency patterns.

### Explicit Lazy Breaks - Selected

- **Strengths**: Deterministic behavior with explicit opt-in.
- **Constraints**: Requires explicit Lazy declaration and guard logic.

---

## Selection Guidance

- If a dependency is required at construction time, keep it as a strong edge.
- If a dependency is only needed after construction, wrap it as
  [`Lazy`](../../../../packages/di-effect-core/src/di_effect_core/runtime/lazy.py).
- Treat any strong-edge cycle as a framework error.

### Derivation Steps - From Invariants to Design

1. Determinism -> graphlib-based cycle detection.
1. Explicit breaks -> Lazy edges only.

---

## Architecture Boundary

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph Core["Core"]
 direction TB
 Graph["DependencyGraph"]:::core
 Detector["Cycle detector"]:::core
 Guard["Lazy guard"]:::core
 Graph --> Detector
 Graph --> Guard
 end
 subgraph User["User layer"]
 direction TB
 Providers["Providers"]:::user
 LazyDependencies["Lazy dependencies"]:::user
 end
 Providers --> Graph
 LazyDependencies --> Guard
 classDef core fill:#ffffff,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef user fill:#f1f5f9,stroke:#64748b,stroke-width:2px,color:#0f172a
```

**Isolation Mechanism**: Cycle detection is core-only; users opt into Lazy edges explicitly.

---

## Impact Assessment

### Advantages

- **Deterministic failure**: Cycles are detected early and reported with stable diagnostics.
- **Explicit flexibility**: Lazy edges allow valid deferred dependencies.

### Risks and Mitigations

| Risk                  | Impact                | Level  | Mitigation                              |
| --------------------- | --------------------- | ------ | --------------------------------------- |
| Overuse of Lazy       | Hidden runtime cycles | Medium | Guard + documentation                   |
| Cycle false positives | Blocked resolution    | Low    | Stable ordering and explicit Lazy edges |

**Acceptance**: Implementation stage only.

1. Cycle detection rejects strong-edge cycles with stable path output.
1. Lazy guard detects re-entrant resolution and raises
   [`DependencyCycleError`][implementation-cycle-implementation].
1. Cycle diagnostics include DepKey metadata and entrypoint key.

---

## Alternatives

| Option                  | Assessment                 | Conclusion  |
| ----------------------- | -------------------------- | ----------- |
| Allow cycles by default | Non-deterministic runtime  | Not adopted |
| Reject all cycles       | Blocks valid lazy patterns | Not adopted |

---

## References

- [ADR-007](adr-007-exceptions-implementation.md): Exceptions implementation strategy
- [ADR-008](adr-008-backports-integration.md): Retired runtime-backport boundary
- [ADR-028](adr-028-error-channel-policy.md): Error channel policy
- [ADR-030](adr-030-dependency-key-policy.md): Dependency key policy
- [ADR-001](adr-001-immutability.md): Immutability for core data structures

---

## Appendix

### Design Prototypes - Illustrative Only

```python
from typing import Iterable, List, Tuple
from graphlib import CycleError, TopologicalSorter

Edge = Tuple[object, object, bool]  # (src, dst, is_lazy)


def detect_cycles(edges: Iterable[Edge]) -> List[object]:
    ts = TopologicalSorter()
    for src, dst, is_lazy in edges:
        if is_lazy:
            continue
        ts.add(src, dst)
    try:
        list(ts.static_order())
        return []
    except CycleError as exc:
        cycle = list(exc.args[1]) if len(exc.args) > 1 else []
        return cycle + [cycle[0]] if cycle else []
```

---

## Decision Change Ledger

| Version | Date       | Change Class | Authority Delta | Impact                                                             | Evidence                                                        |
| ------- | ---------- | ------------ | --------------- | ------------------------------------------------------------------ | --------------------------------------------------------------- |
| 1.0     | 2026-01-26 | Accepted     | Initial version | Establishes initial architecture authority for the declared scope. | [Problem Statement](#problem-statement) + [Decision](#decision) |

[config-python-portability-authority-config]: ../../../../.config/tooling/repo/python_portability_authority.toml
[external-api]: https://www.attrs.org/en/stable/api.html
[implementation-cycle-implementation]: ../../../../packages/di-effect-core/src/di_effect_core/exceptions/resolution/cycle.py
[policy-context-rationale-attrs-reduce-boilerplate]: ../../../../rules/guidelines/decision/context-rationale.md#attrs-reduce-boilerplate
