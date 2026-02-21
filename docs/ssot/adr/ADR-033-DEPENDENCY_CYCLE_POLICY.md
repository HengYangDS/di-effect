# ADR-033: Dependency Cycle Policy

- **Decision Makers**: Architecture Committee | Tech Lead
- **Priority**: P0
- **Status**: Accepted
- **Decision Date**: 2026-01-26
- **Updated**: 2026-01-26
- **Latest Version**: 1.0
- **Scope**: di-effect-core / Core / dependency graph
- **Constraints**: See [Constraints](#constraints)
- **Reference map**: [../guides/data-platform/00_INTRO/02_OVERVIEW.md](../guides/data-platform/00_INTRO/02_OVERVIEW.md) (Dao -> Fa -> Shu -> Yong)

> **Boundary Statement**: This ADR defines how dependency cycles are detected and handled; it does not alter dependency graph export formats.
>
> **Ops Note**: Error payloads follow ADR-007 and ADR-028; DepKey identity is defined in ADR-030.
>
> **Release Gate**: See "Acceptance" in [Impact Assessment](#impact-assessment) (if applicable)
>
> **Usage**: Cycles are framework errors unless explicitly broken by Lazy edges.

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

Dependency cycles create non-terminating resolution paths and unpredictable initialization order. In an enterprise DI system, cycle handling must be deterministic, explicit, and observable.

Explicit lazy dependencies can break cycles safely when the dependency is truly optional at construction time. The framework must distinguish between strong and lazy edges to preserve correctness.

______________________________________________________________________

## Problem Statement

**Core Question**: How should di-effect-core detect and handle dependency cycles while allowing explicit lazy breaks?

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

- Dependency graphs use DepKey identity (ADR-030).
- graphlib or graphlib_backport provides deterministic cycle detection.
- Lazy dependencies are declared explicitly by the provider signature or registration.

### Non-Goals

- Automatic cycle resolution or silent fallback.
- Heuristic detection based on runtime exceptions.
- Cycle handling that differs between sync and async resolution.

### Performance and Stability Targets

**Budget note**: Targets are centralized in `guides/perf/01_BENCHMARKS.md` (ADR Budget Targets). This ADR defines which budgets apply.

______________________________________________________________________

## Constraints

- **Compatibility**: Python 3.6-3.13; CI matrix SSOT in `tox.ini` `envlist` (see [tox.ini](../../../tox.ini)).
- **Backports**: Use `graphlib` stdlib or `graphlib_backport` on Python < 3.9 (ADR-008).
- **DepKey identity**: Dependency identity uses DepKey wrappers (ADR-030).
- **Error policy**: Dependency cycles are framework errors (ADR-028).
- **Exceptions**: Use core exception types for cycle errors (ADR-007).
- **Immutability**: Graph structures are immutable (ADR-001).
- **Project Standard**: Use `di_effect_compat.attrs.frozen` for simple value objects; no dataclasses (see [guidelines.md](../../rules/guidelines.md)).

**Continued**:

- **Dependency Versions**: Version ranges SSOT in [pyproject.toml](../../../pyproject.toml).
- **Dependency reuse**: Prefer stdlib/backports and `lazy-object-proxy` where a Lazy proxy is required; avoid bespoke graph algorithms.
- **SSOT**: Compatibility and dependency policy are referenced here, not duplicated.

______________________________________________________________________

## Decision

**Selected Approach**: Treat strong-edge cycles as errors; allow explicit lazy edges to break cycles with runtime guards.

### Key Properties Coverage

| Invariant       | How the design guarantees it                  |
| --------------- | --------------------------------------------- |
| Determinism     | graphlib-based detection with stable ordering |
| Explicit breaks | Lazy edges are required to break cycles       |

### Key Object Mapping - SSOT

| Component    | Data Structure         | Rationale                  |
| ------------ | ---------------------- | -------------------------- |
| Strong edge  | DepKey -> DepKey       | Required dependency        |
| Lazy edge    | DepKey -> Lazy[DepKey] | Explicit cycle break       |
| Cycle error  | DependencyCycleError   | Structured diagnostics     |
| Cycle report | List[DepKey]           | Stable, ordered cycle path |

**Notes**:

- Cycle detection runs on the strong-edge graph only.
- Lazy edges are removed from cycle detection but are guarded at runtime.
- If Lazy resolution re-enters a currently resolving key, raise DependencyCycleError with a lazy marker.

______________________________________________________________________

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

______________________________________________________________________

## Selection Guidance

- If a dependency is required at construction time, keep it as a strong edge.
- If a dependency is only needed after construction, wrap it as Lazy.
- Treat any strong-edge cycle as a framework error.

### Derivation Steps - From Invariants to Design

1. Determinism -> graphlib-based cycle detection.
1. Explicit breaks -> Lazy edges only.

______________________________________________________________________

## Architecture Boundary

```mermaid
%%{init: {"theme": "neutral", "flowchart": {"nodeSpacing": 24, "rankSpacing": 28, "padding": 4, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontSize": "12px"}}}%%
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

______________________________________________________________________

## Impact Assessment

### Advantages

- **Deterministic failure**: Cycles are detected early and reported clearly.
- **Explicit flexibility**: Lazy edges allow valid deferred dependencies.

### Risks and Mitigations

| Risk                  | Impact                | Level  | Mitigation                              |
| --------------------- | --------------------- | ------ | --------------------------------------- |
| Overuse of Lazy       | Hidden runtime cycles | Medium | Guard + documentation                   |
| Cycle false positives | Blocked resolution    | Low    | Stable ordering and explicit Lazy edges |

**Acceptance**: Implementation stage only.

1. Cycle detection rejects strong-edge cycles with stable path output.
1. Lazy guard detects re-entrant resolution and raises DependencyCycleError.
1. Cycle diagnostics include DepKey metadata and entrypoint key.

______________________________________________________________________

## Alternatives

| Option                  | Assessment                 | Conclusion  |
| ----------------------- | -------------------------- | ----------- |
| Allow cycles by default | Non-deterministic runtime  | Not adopted |
| Reject all cycles       | Blocks valid lazy patterns | Not adopted |

______________________________________________________________________

## References

- **ADR-007**: Exceptions implementation strategy
- **ADR-008**: Backports integration
- **ADR-028**: Error channel policy
- **ADR-030**: Dependency key policy
- **ADR-001**: Immutability for core data structures

______________________________________________________________________

## Appendix

### A. Design Prototypes - Illustrative Only

```python
from typing import Iterable, List, Tuple
from graphlib import CycleError, TopologicalSorter

Edge = Tuple[object, object, bool] # (src, dst, is_lazy)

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

______________________________________________________________________

## Version History

| Version | Date       | Change          |
| ------- | ---------- | --------------- |
| 1.0     | 2026-01-26 | Initial version |
