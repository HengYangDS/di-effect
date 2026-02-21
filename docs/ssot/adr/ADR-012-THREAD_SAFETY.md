# ADR-012: Thread Safety Strategy

- **Decision Makers**: Architecture Committee | Tech Lead
- **Priority**: P1
- **Status**: Accepted
- **Decision Date**: 2026-01-21
- **Updated**: 2026-01-26
- **Latest Version**: 2.2
- **Scope**: di-effect-core / Core
- **Constraints**: See [Constraints](#constraints)
- **Reference map**: [../guides/data-platform/00_INTRO/02_OVERVIEW.md](../guides/data-platform/00_INTRO/02_OVERVIEW.md) (Dao -> Fa -> Shu -> Yong)

> **Boundary Statement**: This ADR defines thread-safety rules for core registries/scopes and Injectors; user concurrency models are out of scope; it applies to di-effect-core.
>
> **Release Gate**: See "Acceptance" in [Impact Assessment](#impact-assessment) (if applicable)
>
> **Usage**: Lock-free reads, locked writes in Scope, and explicit thread-safe injector variants.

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

Injectors often run in multi-threaded environments. Full thread safety can add overhead, so the framework needs an explicit strategy that keeps the fast path lean.

______________________________________________________________________

## Problem Statement

**Core Question**: How should the framework provide thread safety without imposing unnecessary overhead on single-threaded use?

### First-Principles Requirements - Invariants

- **Safety**: Concurrent reads must be safe.
- **Predictability**: Write paths must be serialized where needed.

### Functional Requirements

- Provide a thread-safe injector variant.
- Avoid locking on read-heavy paths.
- Keep the default path lightweight.
- Serialize Scope writes with a single lock per Scope instance.

### Assumptions

- **Immutable core**: Registry/graph/plan are immutable (ADR-001).
- **Explicit opt-in**: ThreadSafeInjector is selected explicitly by users.
- **Single-process**: Thread safety is per-process; no cross-process coordination.

### Non-Goals

- **Lock-free writes**: Scope write path remains locked for correctness.
- **Global locking**: No global lock across all Injectors.
- **Thread pooling**: Thread management is not part of thread safety strategy.

### Performance and Stability Targets

**Budget note**: Targets are centralized in `guides/perf/01_BENCHMARKS.md` (ADR Budget Targets). This ADR defines which budgets apply.

______________________________________________________________________

## Constraints

- **Immutability**: Core structures are immutable (ADR-001).
- **Scope writes**: Locks apply to mutable Scope store only.
- **Compatibility**: Python 3.6-3.13; CI matrix SSOT in `tox.ini` `envlist` (see [tox.ini](../../../tox.ini)).
- **Backports**: Allowed; typing-only backports use `typing_extensions` (ADR-009).
- **Project Standard**: Use `di_effect_compat.attrs.frozen` for simple value objects; no dataclasses (see [guidelines.md](../../rules/guidelines.md)).
- **Dependency Policy**: Use stdlib locking primitives; avoid bespoke concurrency stacks.
- **Dependency reuse**: Prefer mature packages in `pyproject.toml`; avoid bespoke frameworks.

**Continued**:

- **Backend consistency**: MapBackend selection is process-wide and must not vary across threads (ADR-029).
- **Scope binding**: Scope remains version-bound (ADR-001, ADR-005).
- **Dependency Versions**: Version ranges SSOT in [pyproject.toml](../../../pyproject.toml).
- **SSOT**: Compatibility and dependency policy are referenced here, not duplicated.

______________________________________________________________________

## Decision

**Selected Approach**: Provide an explicit ThreadSafeInjector; default Injector remains non-thread-safe.

**Notes**:

- ThreadSafeInjector must not allow mixed-version instances within a Scope.

### Key Properties Coverage

| Invariant        | How the design guarantees it          |
| ---------------- | ------------------------------------- |
| Safe concurrency | Lock-free reads + locked Scope writes |
| Predictability   | Explicit thread-safe variant          |

______________________________________________________________________

## Rationale

### Single-threaded-Safe Injector Only

- **Strengths**: Simpler configuration.
- **Constraints**: Adds overhead to all users.

### Explicit ThreadSafeInjector - Selected

- **Strengths**: Users opt in to safety when needed.
- **Constraints**: Requires user awareness and documentation.

______________________________________________________________________

## Selection Guidance

- Use ThreadSafeInjector in multi-threaded environments.
- Use default Injector for single-threaded or async-only workloads.

### Derivation Steps - From Invariants to Design

1. Safety invariant -> lock-free reads, locked Scope writes.
1. Performance -> explicit ThreadSafeInjector option.

______________________________________________________________________

## Architecture Boundary

```mermaid
%%{init: {"theme": "neutral", "flowchart": {"nodeSpacing": 24, "rankSpacing": 28, "padding": 4, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontSize": "12px"}}}%%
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

**Isolation Mechanism**: Only Scope writes are locked; immutable structures remain lock-free across threads.

______________________________________________________________________

## Impact Assessment

### Advantages

- **Performance control**: Users choose the appropriate trade-off.
- **Correctness**: Threaded environments remain safe.

### Risks and Mitigations

| Risk                  | Impact           | Level  | Mitigation              |
| --------------------- | ---------------- | ------ | ----------------------- |
| Wrong injector choice | Concurrency bugs | Medium | Clear docs and defaults |

______________________________________________________________________

## Alternatives

| Option             | Assessment               | Conclusion  |
| ------------------ | ------------------------ | ----------- |
| Always thread-safe | Overhead for all users   | Not adopted |
| Runtime switch     | Complexity and ambiguity | Not adopted |

______________________________________________________________________

## References

- **ADR-001**: Immutability for core data structures
- **ADR-005**: Scope abstraction
- **ADR-029**: MapBackend strategy and diagnostics

______________________________________________________________________

## Appendix

### A. Design Prototypes - Representative Examples

#### A1. ThreadSafeInjector Sketch - Illustrative Only

```python
from typing import Any
from di_effect_core.injector.core import Injector

class ThreadSafeInjector(Injector):
    def resolve(self, typ: Any) -> Any:
        # Read-only paths are lock-free; Scope writes are guarded internally.
        return super().resolve(typ)
```

Notes:

- Scope writes remain the only locked path; immutable structures are read safely.
- Scope remains version-bound; version switches require a new Scope.

#### A2. Scope Write Path - Illustrative Only

```python
from typing import Any
from threading import Lock
from di_effect_compat.map_backend import MapBackend, map_backend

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
- This pattern relies on MapBackend semantics (ADR-029).

______________________________________________________________________

## Version History

| Version | Date       | Change                                          |
| ------- | ---------- | ----------------------------------------------- |
| 2.2     | 2026-01-26 | Centralize ADR budget targets in BENCHMARK_SPEC |
| 1.0     | 2026-01-21 | Initial thread safety strategy                  |
