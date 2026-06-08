---
id: ADR-010-async-processing
kind: ADR
status: accepted
owner: architecture-committee
date: 2026-01-21
decision_version: 2.3
decision_changed: 2026-02-28
record_reviewed: 2026-05-13
summary: Async Injector Architecture
supersedes:
superseded_by:
links:
---

# ADR-010: Async Injector Architecture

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

> **Boundary Statement**: This ADR defines the async execution path without changing synchronous
> semantics; it applies to [di-effect-core](../../../../packages/di-effect-core/README.md).
>
> **Release Gate**: See "Acceptance" in [Impact Assessment](#impact-assessment) (if applicable)
>
> **Usage**: Async execution is opt-in; the sync path remains the default.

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
- [Compatibility Strategy](#compatibility-strategy)
- [Alternatives](#alternatives)
- [References](#references)
- [Appendix](#appendix)
- [Decision Change Ledger](#decision-change-ledger)

---

## Background

I/O-bound workloads benefit from async resolution and execution. The framework must provide an async
path while preserving the synchronous API and semantics.

---

## Problem Statement

**Core Question**: How can the framework support async dependency resolution and execution without
breaking synchronous semantics?

### First-Principles Requirements - Invariants

- **Semantic parity**: Async and sync paths produce equivalent results.
- **Explicit opt-in**: Async behavior must not be implicit in the sync path.

### Functional Requirements

- Support async resolution and execution.
- Provide a compatibility path for sync dependencies.
- Avoid third-party event loop dependencies.
- Preserve deterministic ordering of dependency resolution results.
- Propagate exceptions as framework errors unless explicitly captured by Result Safe APIs.
- Preserve Result boundary rules when async functions return raw values.

### Assumptions

- **Async is opt-in**: Users select AsyncInjector explicitly for async workloads.
- **Asyncio baseline**: The default asyncio event loop is available in supported runtimes.
- **Mixed providers**: AsyncInjector can handle sync and async providers via `run_sync_callable`.

### Non-Goals

- **Alternative event loops**: No uvloop or third-party loop dependencies in core.
- **CPU-bound parallelism**: AsyncInjector is not a CPU parallelism tool.
- **Implicit async**: Sync Injector does not auto-detect or switch to async.

### Performance and Stability Targets

**Budget note**: Targets are centralized in
[ADR Budget Targets](../../../guides/perf/benchmarks.md). This ADR defines which budgets apply.

---

## Constraints

- **Runtime**: Use asyncio only; no alternative event loops.
- **Sync offload**: Use the repo-owned `run_sync_callable` helper (executor-backed) for sync work
  inside async flows.
- **Async context managers**: Use Python 3.12 stdlib `contextlib.asynccontextmanager`.
- **Context propagation**: Request scope uses Python 3.12 stdlib `contextvars`.
- **TypeVar Policy**: Core type variables follow [ADR-009](adr-009-type-variable-management.md).
- **Compatibility**: Python 3.12 runtime floor; Python 3.13/3.14 portability lanes in
  [Python portability authority][config-python-portability-authority-config]; CI matrices and
  [tox.ini](../../../../tox.ini) are projections.
- **Project Standard**: Use [`attrs.frozen`][external-api] for simple value objects; no dataclasses
  ([Guidelines: Context + Rationale (Docs
  Mirror)][policy-context-rationale-attrs-reduce-boilerplate]).

**Continued**:

- **Dependency Versions**: Version ranges are owned by [pyproject.toml](../../../../pyproject.toml).
- **Dependency reuse**: Prefer Python 3.12 stdlib and repo-owned helpers; avoid custom event loop
  wrappers.
- **Authority**: Compatibility and dependency policy are referenced here, not duplicated.

---

## Decision

**Selected Approach**: Provide an [`AsyncInjector`][implementation-asyncio-implementation] with
gather-based concurrency; sync dependencies run via the repo-owned
[`run_sync_callable`][implementation-concurrency-implementation] helper (executor-backed) when the
relevant scope requires it.

### Key Properties Coverage

| Invariant       | How the design guarantees it                                                                                        |
| --------------- | ------------------------------------------------------------------------------------------------------------------- |
| Semantic parity | Async path mirrors sync resolution semantics                                                                        |
| Explicit opt-in | Separate [`AsyncInjector`](../../../../packages/di-effect-core/src/di_effect_core/injector/variants/asyncio.py) API |

---

## Rationale

### Sync-Only

- **Strengths**: Simplicity.
- **Constraints**: Poor I/O throughput for async workloads.

### AsyncInjector - Selected

- **Strengths**: I/O parallelism without altering sync semantics.
- **Constraints**: Requires async-aware integration by users.

---

## Selection Guidance

- Use AsyncInjector for I/O-bound workloads.
- Use sync Injector for CPU-bound or prior code.

### Derivation Steps - From Invariants to Design

1. Semantic parity -> AsyncInjector mirrors sync behavior.
1. Compatibility -> use asyncio with the repo-owned `run_sync_callable` helper where sync providers
   need executor-backed bridging.

---

## Architecture Boundary

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph Core["Core"]
 direction TB
 AsyncInjector["AsyncInjector"]:::core
 RunSyncCallable["run_sync_callable helper"]:::core
 AsyncInjector --> RunSyncCallable
 end
 subgraph User["User layer"]
 direction TB
 AsyncProviders["Async providers"]:::user
 SyncProviders["Sync providers"]:::user
 end
 AsyncProviders --> AsyncInjector
 SyncProviders --> ToThread
 classDef core fill:#ffffff,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef user fill:#f1f5f9,stroke:#64748b,stroke-width:2px,color:#0f172a
```

**Isolation Mechanism**: AsyncInjector is the only async entrypoint; sync Injector is unchanged.

---

## Impact Assessment

### Advantages

- **Better throughput**: Async resolution improves I/O-heavy paths.
- **Stability**: Sync path remains stable.

### Risks and Mitigations

| Risk                       | Impact                                | Level  | Mitigation                                                  |
| -------------------------- | ------------------------------------- | ------ | ----------------------------------------------------------- |
| Context switching overhead | Lower gains for CPU work              | Medium | Document suitable scenarios                                 |
| Sync bridging drift        | Sync providers diverge in async flows | Medium | Canonical repo helper `run_sync_callable` plus parity tests |
| Ordering ambiguity         | Non-deterministic resolution          | Medium | Preserve gather order and stable plan ordering              |

---

## Compatibility Strategy

- **Default path**: Sync Injector remains the primary API.
- **Async path**: AsyncInjector is optional and explicit.
- **Fallback**: Provide the repo-owned executor-backed `run_sync_callable` helper where needed;
  ADR-008 remains historical context for retired runtime backport paths.

---

## Alternatives

| Option                 | Assessment                           | Conclusion  |
| ---------------------- | ------------------------------------ | ----------- |
| Sync-only              | Insufficient for I/O-heavy workloads | Not adopted |
| Third-party event loop | Added dependency and complexity      | Not adopted |

---

## References

- **[ADR-008](adr-008-backports-integration.md)**: Retired runtime-backport boundary
- **[ADR-012](adr-012-thread-safety.md)**: Thread safety strategy
- **[ADR-013](adr-013-progressive-compilation.md)**: Progressive compilation

---

## Appendix

### Design Prototypes - Representative Examples

#### AsyncInjector Sketch - Illustrative Only

```python
import asyncio
from typing import Any, Callable, Dict

from di_effect_core.concurrency.asyncio import run_sync_callable
from di_effect_core.result.base import Result


class AsyncInjector:
    def __init__(self) -> None:
        self._registry: Dict[Any, Any] = {}

    async def resolve(self, dep_key) -> Any:
        """Resolve a single dependency (sync factories use run_sync_callable)."""
        # Registry/scope integration omitted for brevity.
        reg = self._registry[dep_key]
        if asyncio.iscoroutinefunction(reg.factory):
            return await reg.factory()
        return await run_sync_callable(reg.factory)

    async def resolve_all(self, dep) -> Dict[str, Any]:
        # Use a stable input sequence; MapBackend order is not guaranteed (ADR-029).
        items = sorted(dep.items(), key=lambda item: item[0])
        tasks = [self.resolve(dep_key) for _name, dep_key in items]
        resolved = await asyncio.gather(*tasks)
        return {name: value for (name, _), value in zip(items, resolved)}

    async def run(self, computation, **overrides) -> "Result[Exception, Any]":
        to_resolve = {
            name: dep_key
            for name, dep_key in computation.dep.items()
            if name not in overrides
        }
        resolved_dependencies = await self.resolve_all(to_resolve)
        ctx = {**resolved_dependencies, **overrides}

        if asyncio.iscoroutinefunction(computation._fn):
            value = await computation._fn(**ctx)
            return value if isinstance(value, Result) else Result.success(value)
        return computation.effect.run(ctx)
```

Notes:

- AsyncInjector is opt-in; sync Injector remains the default.
- Ordering follows a stable dependency sequence (sorted by name). If order must match signature
  order, ensure the dependency map preserves insertion order.
- The `run_sync_callable` helper is repo-owned (see
  [`di_effect_core.concurrency.asyncio`][implementation-concurrency-implementation]) and avoids
  extra dependencies.

---

## Decision Change Ledger

| Version | Date       | Change Class | Authority Delta                              | Impact                                                             | Evidence                                                        |
| ------- | ---------- | ------------ | -------------------------------------------- | ------------------------------------------------------------------ | --------------------------------------------------------------- |
| 2.3     | 2026-02-28 | Amended      | Doc maintenance: update Result import paths. | Changes active ruling while preserving the decision identity.      | [References](#references) + [Decision](#decision)               |
| 2.2     | 2026-01-26 | Amended      | Rename deps node ids to providers in diagram | Changes active ruling while preserving the decision identity.      | [Decision](#decision) + [Rationale](#rationale)                 |
| 1.0     | 2026-01-21 | Accepted     | Initial async direction                      | Establishes initial architecture authority for the declared scope. | [Problem Statement](#problem-statement) + [Decision](#decision) |

[config-python-portability-authority-config]: ../../../../.config/tooling/repo/python_portability_authority.toml
[external-api]: https://www.attrs.org/en/stable/api.html
[implementation-asyncio-implementation]: ../../../../packages/di-effect-core/src/di_effect_core/injector/variants/asyncio.py
[implementation-concurrency-implementation]: ../../../../packages/di-effect-core/src/di_effect_core/concurrency/asyncio.py
[policy-context-rationale-attrs-reduce-boilerplate]: ../../../../rules/guidelines/decision/context-rationale.md#attrs-reduce-boilerplate
