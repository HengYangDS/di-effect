---
id: ADR-012-thread-safety
kind: ADR
status: accepted
owner: architecture-committee
date: 2026-01-21
decision_version: 2.2
decision_changed: 2026-01-26
record_reviewed: 2026-05-13
summary: Thread Safety Strategy
supersedes:
superseded_by:
links:
---

# ADR-012: Thread Safety Strategy

- **Decision Makers**: Architecture Committee | Tech Lead
- **Priority**: P1
- **Status**: Accepted
- **Decision Date**: 2026-01-21
- **Decision Version**: 2.2
- **Decision Change Date**: 2026-01-26
- **Record Review Date**: 2026-05-13
- **Scope**: [di-effect-core](../../../../packages/di-effect-core/README.md) / Core
- **Constraints**: See [Constraints](#constraints)
- **Reference map**: [ADR Index](../adr-index.md)

> **Boundary Statement**: This ADR defines thread-safety rules for core registries/scopes and
> Injectors; user concurrency models are out of scope; it applies to
> [di-effect-core](../../../../packages/di-effect-core/README.md).
>
> **Release Gate**: See "Acceptance" in [Impact Assessment](#impact-assessment) (if applicable)
>
> **Usage**: Lock-free reads, locked writes in Scope, and explicit thread-safe injector variants.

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

Injectors often run in multi-threaded environments. Full thread safety can add overhead, so the
framework needs an explicit strategy that keeps the fast path lean.

---

## Problem Statement

**Core Question**: How should the framework provide thread safety without imposing unnecessary
overhead on single-threaded use?

### First-Principles Requirements - Invariants

- **Safety**: Concurrent reads must be safe.
- **Predictability**: Write paths must be serialized where needed.

### Functional Requirements

- Provide a thread-safe injector variant.
- Avoid locking on read-heavy paths.
- Keep the default path lightweight.
- Serialize Scope writes with a single lock per Scope instance.

### Assumptions

- **Immutable core**: Registry/graph/plan are immutable ([ADR-001](adr-001-immutability.md)).
- **Explicit opt-in**: ThreadSafeInjector is selected explicitly by users.
- **Single-process**: Thread safety is per-process; no cross-process coordination.

### Non-Goals

- **Lock-free writes**: Scope write path remains locked for correctness.
- **Global locking**: No global lock across all Injectors.
- **Thread pooling**: Thread management is not part of thread safety strategy.

### Performance and Stability Targets

**Budget note**: Targets are centralized in
[ADR Budget Targets](../../../guides/perf/benchmarks.md). This ADR defines which budgets apply.

---

## Constraints

- **Immutability**: Core structures are immutable ([ADR-001](adr-001-immutability.md)).
- **Scope writes**: Locks apply to mutable Scope store only.
- **Compatibility**: Python 3.12 runtime floor; Python 3.13/3.14 portability lanes in
  [Python portability authority][config-python-portability-authority-config]; CI matrices and
  [tox.ini](../../../../tox.ini) are projections.
- **Typing portability**: Use stdlib typing surfaces directly; future typing-backport use requires a
  new governed Python portability contract; runtime backport wrappers are retired.
- **Project Standard**: Use [`attrs.frozen`][external-api] for simple value objects; no dataclasses
  ([Guidelines: Context + Rationale (Docs
  Mirror)][policy-context-rationale-attrs-reduce-boilerplate]).
- **Dependency Policy**: Use stdlib locking primitives; avoid bespoke concurrency stacks.
- **Dependency reuse**: Prefer mature packages in [`pyproject.toml`](../../../../pyproject.toml);
  avoid bespoke frameworks.

**Continued**:

- **Backend consistency**: MapBackend selection is process-wide and must not vary across threads
  ([ADR-029](adr-029-mapbackend-strategy.md)).
- **Scope binding**: Scope remains version-bound ([ADR-001](adr-001-immutability.md),
  [ADR-005](adr-005-scope-abstraction.md)).
- **Dependency Versions**: Version ranges SSOT in [pyproject.toml](../../../../pyproject.toml).
- **SSOT**: Compatibility and dependency policy are referenced here, not duplicated.

---

## Decision

**Selected Approach**: Provide an explicit
[`ThreadSafeInjector`][implementation-threading-implementation]; default
[`Injector`][implementation-core-implementation] remains non-thread-safe.

**Notes**:

- [`ThreadSafeInjector`][implementation-threading-implementation] must not allow mixed-version
  instances within a Scope.

### Key Properties Coverage

| Invariant        | How the design guarantees it          |
| ---------------- | ------------------------------------- |
| Safe concurrency | Lock-free reads + locked Scope writes |
| Predictability   | Explicit thread-safe variant          |

---

## Rationale

### Single-threaded-Safe Injector Only

- **Strengths**: Simpler configuration.
- **Constraints**: Adds overhead to all users.

### Explicit ThreadSafeInjector - Selected

- **Strengths**: Users opt in to safety when the relevant scope requires it.
- **Constraints**: Requires user awareness and documentation.

---

## Selection Guidance

- Use ThreadSafeInjector in multi-threaded environments.
- Use default Injector for single-threaded or async-only workloads.

### Derivation Steps - From Invariants to Design

1. Safety invariant -> lock-free reads, locked Scope writes.
1. Performance -> explicit ThreadSafeInjector option.

---

## Architecture Boundary

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph Core["Core"]
 direction TB
 Injector["Injector"]:::core
 ThreadSafe["ThreadSafeInjector"]:::core
 Scope["Scope store"]:::core
 ThreadSafe --> Scope
 Injector --> Scope
 end
 subgraph User["User layer"]
 direction TB
 Threads["Threads"]:::user
 Single["Single-thread apps"]:::user
 end
 Threads --> ThreadSafe
 Single --> Injector
 classDef core fill:#ffffff,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef user fill:#f1f5f9,stroke:#64748b,stroke-width:2px,color:#0f172a
```

**Isolation Mechanism**: Only Scope writes are locked; immutable structures remain lock-free across
threads.

---

## Impact Assessment

### Advantages

- **Performance control**: Users choose the appropriate trade-off.
- **Correctness**: Threaded environments remain safe.

### Risks and Mitigations

| Risk                  | Impact           | Level  | Mitigation              |
| --------------------- | ---------------- | ------ | ----------------------- |
| Wrong injector choice | Concurrency bugs | Medium | Clear docs and defaults |

---

## Alternatives

| Option             | Assessment               | Conclusion  |
| ------------------ | ------------------------ | ----------- |
| Always thread-safe | Overhead for all users   | Not adopted |
| Runtime switch     | Complexity and ambiguity | Not adopted |

---

## References

- **[ADR-001](adr-001-immutability.md)**: Immutability for core data structures
- **[ADR-005](adr-005-scope-abstraction.md)**: Scope abstraction
- **[ADR-029](adr-029-mapbackend-strategy.md)**: MapBackend strategy and diagnostics

---

## Appendix

### Design Prototypes - Representative Examples

#### ThreadSafeInjector Sketch - Illustrative Only

```python
from typing import Any
from di_effect_core.injector.variants.core import Injector


class ThreadSafeInjector(Injector):
    def resolve(self, typ: Any) -> Any:
        # Read-only paths are lock-free; Scope writes are guarded internally.
        return super().resolve(typ)
```

Notes:

- Scope writes remain the only locked path; immutable structures are read safely.
- Scope remains version-bound; version switches require a new Scope.

#### Scope Write Path - Illustrative Only

```python
from typing import Any
from threading import Lock
from di_effect_core.runtime.maps.backend import MapBackend, map_backend


class ScopeStore:
    def __init__(self) -> None:
        self._instances: MapBackend = map_backend()
        self._lock = Lock()

    def get_or_create(self, key: Any, factory: Any) -> Any:
        if key in self._instances:
            return self._instances[key]
        with self._lock:
            if key in self._instances:
                return self._instances[key]
            instance = factory()
            self._instances = self._instances.set(key, instance)
            return instance
```

Notes:

- Lock is only held on writes; reads remain lock-free.
- This pattern relies on [MapBackend][implementation-backend-implementation] semantics
  ([ADR-029](adr-029-mapbackend-strategy.md)).

---

## Decision Change Ledger

| Version | Date       | Change Class | Authority Delta                                 | Impact                                                             | Evidence                                                                |
| ------- | ---------- | ------------ | ----------------------------------------------- | ------------------------------------------------------------------ | ----------------------------------------------------------------------- |
| 2.2     | 2026-01-26 | Amended      | Centralize ADR budget targets in BENCHMARK_SPEC | Changes active ruling while preserving the decision identity.      | [Performance and Stability Targets](#performance-and-stability-targets) |
| 1.0     | 2026-01-21 | Accepted     | Initial thread safety strategy                  | Establishes initial architecture authority for the declared scope. | [Problem Statement](#problem-statement) + [Decision](#decision)         |

[config-python-portability-authority-config]: ../../../../.config/tooling/repo/python_portability_authority.toml
[external-api]: https://www.attrs.org/en/stable/api.html
[implementation-backend-implementation]: ../../../../packages/di-effect-core/src/di_effect_core/runtime/maps/backend.py
[implementation-core-implementation]: ../../../../packages/di-effect-core/src/di_effect_core/injector/variants/core.py
[implementation-threading-implementation]: ../../../../packages/di-effect-core/src/di_effect_core/injector/variants/threading.py
[policy-context-rationale-attrs-reduce-boilerplate]: ../../../../rules/guidelines/decision/context-rationale.md#attrs-reduce-boilerplate
