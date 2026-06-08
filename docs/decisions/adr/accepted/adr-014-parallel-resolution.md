---
id: ADR-014-parallel-resolution
kind: ADR
status: accepted
owner: architecture-committee
date: 2026-01-21
decision_version: 2.2
decision_changed: 2026-01-26
record_reviewed: 2026-05-13
summary: Synchronous Parallel Dependency Resolution
supersedes:
superseded_by:
links:
---

# ADR-014: Synchronous Parallel Dependency Resolution

- **Decision Makers**: Architecture Committee | Tech Lead
- **Priority**: P2
- **Status**: Accepted
- **Decision Date**: 2026-01-21
- **Decision Version**: 2.2
- **Decision Change Date**: 2026-01-26
- **Record Review Date**: 2026-05-13
- **Scope**: [di-effect-core](../../../../packages/di-effect-core/README.md) / Core
- **Constraints**: See [Constraints](#constraints)
- **Reference map**: [ADR Index](../adr-index.md)

> **Boundary Statement**: This ADR addresses parallel resolution in the synchronous injector only;
> it applies to [di-effect-core](../../../../packages/di-effect-core/README.md).
>
> **Release Gate**: See "Acceptance" in [Impact Assessment](#impact-assessment) (if applicable)
>
> **Usage**: The synchronous injector remains single-threaded; async resolution is covered in
> [ADR-010](adr-010-async-processing.md).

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

Parallelizing synchronous resolution could improve I/O performance, but the GIL limits CPU gains and
adds complexity to the core path.

---

## Problem Statement

**Core Question**: Should the synchronous injector implement parallel dependency resolution?

### First-Principles Requirements - Invariants

- **Determinism**: Dependency resolution order must remain predictable.
- **Simplicity**: Core sync path should avoid unnecessary concurrency complexity.

### Functional Requirements

- Avoid performance regressions in the default path.
- Preserve compatibility with async resolution in [ADR-010](adr-010-async-processing.md).

### Assumptions

- **Sync default**: Most workloads remain sync; async is opt-in
  ([ADR-010](adr-010-async-processing.md)).
- **Deterministic graphs**: Dependency order is meaningful for diagnostics.
- **GIL impact**: CPU-bound parallelism is constrained in CPython.

### Non-Goals

- **Parallel sync resolution**: No thread pool in sync path.
- **Async emulation**: No hidden async execution under sync APIs.
- **Custom schedulers**: No internal scheduler beyond stdlib.

### Performance and Stability Targets

**Budget note**: Targets are centralized in
[ADR Budget Targets](../../../guides/perf/benchmarks.md). This ADR defines which budgets apply.

---

## Constraints

- **GIL**: Threads do not scale CPU-bound work.
- **Determinism**: Resolution must remain deterministic.
- **Compatibility**: Python 3.12 runtime floor; Python 3.13/3.14 portability lanes in
  [Python portability authority][config-python-portability-authority-config]; CI matrices and
  [tox.ini](../../../../tox.ini) are projections.
- **Dependency reuse**: If revisited, prefer stdlib `concurrent.futures` or optional `joblib` over
  custom pools.
- **Typing portability**: Use stdlib typing surfaces directly; future typing-backport use requires a
  new governed Python portability contract; runtime backport wrappers are retired.
- **Project Standard**: Use [`attrs.frozen`][external-api] for simple value objects; no dataclasses
  ([Guidelines: Context + Rationale (Docs
  Mirror)][policy-context-rationale-attrs-reduce-boilerplate]).
- **Dependency Versions**: Version ranges SSOT in [pyproject.toml](../../../../pyproject.toml).

**Continued**:

- **SSOT**: Compatibility and dependency policy are referenced here, not duplicated.

---

## Decision

**Selected Approach**: Do not implement parallel resolution in the synchronous injector (rejected
proposal).

---

## Rationale

### Parallel Sync Resolution

- **Strengths**: Potential I/O speedups.
- **Constraints**: Adds complexity and overlaps with AsyncInjector.

### Single-threaded Sync Path - Selected

- **Strengths**: Simpler and deterministic.
- **Constraints**: I/O-bound workloads require async path.

---

## Selection Guidance

- Use AsyncInjector when concurrency is required; the sync path remains single-threaded.
- For I/O-bound workloads that cannot move to async, parallelize outside the injector boundary.
- Re-evaluate only with measured bottlenecks and deterministic subgraphs.

### Decision Tree

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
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

---

## Architecture Boundary

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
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

**Isolation Mechanism**: Sync resolution remains deterministic and single-threaded; async
parallelism is handled by AsyncInjector.

---

## Impact Assessment

### Advantages

- **Simplicity**: Fewer concurrency bugs in the sync path.
- **Clarity**: Async path remains the dedicated concurrency mechanism.

### Risks and Mitigations

| Risk                 | Impact           | Level  | Mitigation                          |
| -------------------- | ---------------- | ------ | ----------------------------------- |
| Sync I/O performance | Lower throughput | Medium | Use AsyncInjector for I/O workloads |

---

## Alternatives

| Option                   | Assessment                   | Conclusion  |
| ------------------------ | ---------------------------- | ----------- |
| Thread pool in sync path | Complexity and limited gains | Not adopted |
| Process pool             | High IPC overhead            | Not adopted |

---

## References

- **[ADR-010](adr-010-async-processing.md)**: Async processing
- **[ADR-012](adr-012-thread-safety.md)**: Thread safety strategy

---

## Appendix

### Design Prototypes - Representative Examples

#### Sequential Resolution - Illustrative Only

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

#### External Parallelization Boundary - Illustrative Only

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

### Rejected ThreadPool Sketch - Illustrative Only

```python
from typing import Any
from concurrent.futures import ThreadPoolExecutor


def resolve_parallel(dependencies: Any, resolve: Any) -> Any:
    with ThreadPoolExecutor(max_workers=4) as pool:
        return list(pool.map(resolve, dependencies))
```

Notes:

- Rejected due to GIL limits, determinism risk, and overlap with AsyncInjector.
- If revisited, use stdlib executors or optional joblib ([Constraints](#constraints)).

### Re-evaluation Triggers - Enterprise

- Sync resolution bottleneck dominates and async migration is impossible.
- Dependency graph shows stable, parallel-safe subtrees.
- Measured I/O blocking in sync path exceeds SLOs.

---

## Decision Change Ledger

| Version | Date       | Change Class | Authority Delta                                 | Impact                                                        | Evidence                                                                |
| ------- | ---------- | ------------ | ----------------------------------------------- | ------------------------------------------------------------- | ----------------------------------------------------------------------- |
| 2.2     | 2026-01-26 | Amended      | Centralize ADR budget targets in BENCHMARK_SPEC | Changes active ruling while preserving the decision identity. | [Performance and Stability Targets](#performance-and-stability-targets) |
| 1.0     | 2026-01-21 | Amended      | Rejected sync parallelism                       | Changes active ruling while preserving the decision identity. | [Decision](#decision) + [Rationale](#rationale)                         |

[config-python-portability-authority-config]: ../../../../.config/tooling/repo/python_portability_authority.toml
[external-api]: https://www.attrs.org/en/stable/api.html
[policy-context-rationale-attrs-reduce-boilerplate]: ../../../../rules/guidelines/decision/context-rationale.md#attrs-reduce-boilerplate
