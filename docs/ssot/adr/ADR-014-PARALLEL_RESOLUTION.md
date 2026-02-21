# ADR-014: Synchronous Parallel Dependency Resolution

- **Decision Makers**: Architecture Committee | Tech Lead
- **Priority**: P2
- **Status**: Accepted
- **Decision Date**: 2026-01-21
- **Updated**: 2026-01-26
- **Latest Version**: 2.2
- **Scope**: di-effect-core / Core
- **Constraints**: See [Constraints](#constraints)
- **Reference map**: [../guides/data-platform/00_INTRO/02_OVERVIEW.md](../guides/data-platform/00_INTRO/02_OVERVIEW.md) (Dao -> Fa -> Shu -> Yong)

> **Boundary Statement**: This ADR addresses parallel resolution in the synchronous injector only; it applies to di-effect-core.
>
> **Release Gate**: See "Acceptance" in [Impact Assessment](#impact-assessment) (if applicable)
>
> **Usage**: The synchronous injector remains single-threaded; async resolution is covered in ADR-010.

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

Parallelizing synchronous resolution could improve I/O performance, but the GIL limits CPU gains and adds complexity to the core path.

______________________________________________________________________

## Problem Statement

**Core Question**: Should the synchronous injector implement parallel dependency resolution?

### First-Principles Requirements - Invariants

- **Determinism**: Dependency resolution order must remain predictable.
- **Simplicity**: Core sync path should avoid unnecessary concurrency complexity.

### Functional Requirements

- Avoid performance regressions in the default path.
- Preserve compatibility with async resolution in ADR-010.

### Assumptions

- **Sync default**: Most workloads remain sync; async is opt-in (ADR-010).
- **Deterministic graphs**: Dependency order is meaningful for diagnostics.
- **GIL impact**: CPU-bound parallelism is constrained in CPython.

### Non-Goals

- **Parallel sync resolution**: No thread pool in sync path.
- **Async emulation**: No hidden async execution under sync APIs.
- **Custom schedulers**: No internal scheduler beyond stdlib.

### Performance and Stability Targets

**Budget note**: Targets are centralized in `guides/perf/01_BENCHMARKS.md` (ADR Budget Targets). This ADR defines which budgets apply.

______________________________________________________________________

## Constraints

- **GIL**: Threads do not scale CPU-bound work.
- **Determinism**: Resolution must remain deterministic.
- **Compatibility**: Python 3.6-3.13; CI matrix SSOT in `tox.ini` `envlist` (see [tox.ini](../../../tox.ini)).
- **Dependency reuse**: If revisited, prefer stdlib `concurrent.futures` or optional `joblib` over custom pools.
- **Backports**: Allowed; typing-only backports use `typing_extensions` (ADR-009).
- **Project Standard**: Use `di_effect_compat.attrs.frozen` for simple value objects; no dataclasses (see [guidelines.md](../../rules/guidelines.md)).
- **Dependency Versions**: Version ranges SSOT in [pyproject.toml](../../../pyproject.toml).

**Continued**:

- **SSOT**: Compatibility and dependency policy are referenced here, not duplicated.

______________________________________________________________________

## Decision

**Selected Approach**: Do not implement parallel resolution in the synchronous injector (rejected proposal).

______________________________________________________________________

## Rationale

### Parallel Sync Resolution

- **Strengths**: Potential I/O speedups.
- **Constraints**: Adds complexity and overlaps with AsyncInjector.

### Single-threaded Sync Path - Selected

- **Strengths**: Simpler and deterministic.
- **Constraints**: I/O-bound workloads require async path.

______________________________________________________________________

## Selection Guidance

- Use AsyncInjector when concurrency is required; the sync path remains single-threaded.
- For I/O-bound workloads that cannot move to async, parallelize outside the injector boundary.
- Re-evaluate only with measured bottlenecks and deterministic subgraphs.

### Decision Tree

```mermaid
%%{init: {"theme": "neutral", "flowchart": {"nodeSpacing": 24, "rankSpacing": 28, "padding": 4, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 Start([Need parallel?]) --> Q1{Async injector?}
 Q1 -->|Yes| A1["Use AsyncInjector"]
 Q1 -->|No| Q2{Move work outside?}
 Q2 -->|Yes| A2[Parallelize in app]
 Q2 -->|No| A3[Re-evaluate]
 classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef decision fill:#fff7ed,stroke:#f59e0b,stroke-width:2px,color:#7c2d12
 classDef terminal fill:#eef2ff,stroke:#6366f1,stroke-width:2px,color:#111827
 class A1,A2,A3 step
 class Q1,Q2 decision
 class AsyncInjector,Start terminal
```

### Derivation Steps - From Invariants to Design

1. Determinism invariant -> keep the sync path single-threaded.
1. Simplicity + GIL constraints -> avoid a parallel executor in core sync resolution.
1. Concurrency requirement -> route to AsyncInjector or application-level parallelism.

______________________________________________________________________

## Architecture Boundary

```mermaid
%%{init: {"theme": "neutral", "flowchart": {"nodeSpacing": 24, "rankSpacing": 28, "padding": 4, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph Core["Core"]
 direction TB
 Injector["Injector"]:::core
 Plan["ExecutionPlan"]:::core
 Injector --> Plan
 end
 subgraph User["User layer"]
 direction TB
 Sync["Sync workloads"]:::user
 Async["Async workloads"]:::user
 end
 Sync --> Injector
 Async --> Injector
 classDef core fill:#ffffff,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef user fill:#f1f5f9,stroke:#64748b,stroke-width:2px,color:#0f172a
```

**Isolation Mechanism**: Sync resolution remains deterministic and single-threaded; async parallelism is handled by AsyncInjector.

______________________________________________________________________

## Impact Assessment

### Advantages

- **Simplicity**: Fewer concurrency bugs in the sync path.
- **Clarity**: Async path remains the dedicated concurrency mechanism.

### Risks and Mitigations

| Risk                 | Impact           | Level  | Mitigation                          |
| -------------------- | ---------------- | ------ | ----------------------------------- |
| Sync I/O performance | Lower throughput | Medium | Use AsyncInjector for I/O workloads |

______________________________________________________________________

## Alternatives

| Option                   | Assessment                   | Conclusion  |
| ------------------------ | ---------------------------- | ----------- |
| Thread pool in sync path | Complexity and limited gains | Not adopted |
| Process pool             | High IPC overhead            | Not adopted |

______________________________________________________________________

## References

- **ADR-010**: Async processing
- **ADR-012**: Thread safety strategy

______________________________________________________________________

## Appendix

### A. Design Prototypes - Representative Examples

#### A1. Sequential Resolution - Illustrative Only

```python
from typing import Any
def resolve_sequential(plan: Any, resolver: Any) -> Any:
    results = []
    for step in plan.steps:
        results.append(resolver(step))
    return results
```

Notes:

- Sync path remains deterministic and single-threaded.
- Parallelism is an explicit boundary decision outside core.

#### A2. External Parallelization Boundary - Illustrative Only

```python
from typing import Any
from concurrent.futures import ThreadPoolExecutor

def resolve_in_app_boundary(steps: Any, resolver: Any, max_workers: Any = 4) -> Any:
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        futures = [pool.submit(resolver, step) for step in steps]
        return [f.result() for f in futures]
```

Notes:

- If parallelism is required, do it at the application boundary.
- For large pipelines, consider optional `joblib` (extras `parallel`), not core changes.

### B. Rejected ThreadPool Sketch - Illustrative Only

```python
from typing import Any
from concurrent.futures import ThreadPoolExecutor

def resolve_parallel(dependencies: Any, resolve: Any) -> Any:
    with ThreadPoolExecutor(max_workers=4) as pool:
        return list(pool.map(resolve, dependencies))
```

Notes:

- Rejected due to GIL limits, determinism risk, and overlap with AsyncInjector.
- If revisited, use stdlib executors or optional joblib (ADR-014 Constraints).

### C. Re-evaluation Triggers - Enterprise

- Sync resolution bottleneck dominates and async migration is impossible.
- Dependency graph shows stable, parallel-safe subtrees.
- Measured I/O blocking in sync path exceeds SLOs.

______________________________________________________________________

## Version History

| Version | Date       | Change                                          |
| ------- | ---------- | ----------------------------------------------- |
| 2.2     | 2026-01-26 | Centralize ADR budget targets in BENCHMARK_SPEC |
| 1.0     | 2026-01-21 | Rejected sync parallelism                       |
