# ADR-010: Async Injector Architecture

- **Decision Makers**: Architecture Committee | Tech Lead
- **Priority**: P1
- **Status**: Accepted
- **Decision Date**: 2026-01-21
- **Updated**: 2026-02-28
- **Last Updated**: 2026-03-01
- **Latest Version**: 2.3
- **Scope**: [di-effect-core](../../../packages/di-effect-core/README.md) / Core
- **Constraints**: See [Constraints](#constraints)
- **Reference map**: [ADR Index](../adr-index.md)

> **Boundary Statement**: This ADR defines the async execution path without changing synchronous
> semantics; it applies to [di-effect-core](../../../packages/di-effect-core/README.md).
>
> **Release Gate**: See "Acceptance" in [Impact Assessment](#impact-assessment) (if applicable)
>
> **Usage**: Async execution is opt-in; the sync path remains the default.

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
- [Compatibility Strategy](#compatibility-strategy)
- [Alternatives](#alternatives)
- [References](#references)
- [Appendix](#appendix)
- [Version History](#version-history)

______________________________________________________________________

## Background

I/O-bound workloads benefit from async resolution and execution. The framework must provide an async
path while preserving the synchronous API and semantics.

______________________________________________________________________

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
- **Mixed providers**: AsyncInjector can handle sync and async providers via `to_thread`.

### Non-Goals

- **Alternative event loops**: No uvloop or third-party loop dependencies in core.
- **CPU-bound parallelism**: AsyncInjector is not a CPU parallelism tool.
- **Implicit async**: Sync Injector does not auto-detect or switch to async.

### Performance and Stability Targets

**Budget note**: Targets are centralized in [ADR Budget Targets](../../guides/perf/benchmarks.md).
This ADR defines which budgets apply.

______________________________________________________________________

## Constraints

- **Runtime**: Use asyncio only; no alternative event loops.
- **Backports**: Use a local `to_thread` shim (executor-backed) on Python 3.6-3.8; shared backports
  must follow [ADR-008](adr-008-backports-integration.md).
- **Async context managers**: Use `asynccontextmanager` from
  [ADR-008](adr-008-backports-integration.md) (async-generator backport on Python < 3.7).
- **Context propagation**: Request scope uses contextvars (stdlib or backport).
- **TypeVar Policy**: Core type variables follow [ADR-009](adr-009-type-variable-management.md).
- **Compatibility**: Python 3.6-3.13; CI matrix SSOT in [`tox.ini`](../../../tox.ini) `envlist` (see
  [tox.ini](../../../tox.ini)).
- **Project Standard**: Use
  [`di_effect_compat.attrs.frozen`](../../../packages/di-effect-compat/src/di_effect_compat/attrs.py)
  for simple value objects; no dataclasses
  ([Guidelines: Context + Rationale (Docs
  Mirror)](../../../rules/guidelines/context_rationale.md#attrs-reduce-boilerplate)).

**Continued**:

- **Dependency Versions**: Version ranges SSOT in [pyproject.toml](../../../pyproject.toml).
- **Dependency reuse**: Prefer stdlib and backports; avoid custom event loop wrappers.
- **SSOT**: Compatibility and dependency policy are referenced here, not duplicated.

______________________________________________________________________

## Decision

**Selected Approach**: Provide an
[`AsyncInjector`](../../../packages/di-effect-core/src/di_effect_core/injector/asyncio.py)
with gather-based concurrency; sync dependencies run via a local
[`to_thread`](../../../packages/di-effect-core/src/di_effect_core/concurrency/asyncio.py)
shim (executor-backed) when needed.

### Key Properties Coverage

| Invariant       | How the design guarantees it                                                                            |
| --------------- | ------------------------------------------------------------------------------------------------------- |
| Semantic parity | Async path mirrors sync resolution semantics                                                            |
| Explicit opt-in | Separate [`AsyncInjector`](../../../packages/di-effect-core/src/di_effect_core/injector/asyncio.py) API |

______________________________________________________________________

## Rationale

### Sync-Only

- **Strengths**: Simplicity.
- **Constraints**: Poor I/O throughput for async workloads.

### AsyncInjector - Selected

- **Strengths**: I/O parallelism without altering sync semantics.
- **Constraints**: Requires async-aware integration by users.

______________________________________________________________________

## Selection Guidance

- Use AsyncInjector for I/O-bound workloads.
- Use sync Injector for CPU-bound or prior code.

### Derivation Steps - From Invariants to Design

1. Semantic parity -> AsyncInjector mirrors sync behavior.
1. Compatibility -> use asyncio with local to_thread shim on Python 3.6-3.8.

______________________________________________________________________

## Architecture Boundary

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph Core["Core"]
 direction TB
 AsyncInjector["AsyncInjector"]:::core
 ToThread["to_thread shim"]:::core
 AsyncInjector --> ToThread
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

______________________________________________________________________

## Impact Assessment

### Advantages

- **Better throughput**: Async resolution improves I/O-heavy paths.
- **Stability**: Sync path remains stable.

### Risks and Mitigations

| Risk                       | Impact                              | Level  | Mitigation                                     |
| -------------------------- | ----------------------------------- | ------ | ---------------------------------------------- |
| Context switching overhead | Lower gains for CPU work            | Medium | Document suitable scenarios                    |
| Version gaps               | to_thread missing on older versions | Medium | Backport and fallback strategy                 |
| Ordering ambiguity         | Non-deterministic resolution        | Medium | Preserve gather order and stable plan ordering |

______________________________________________________________________

## Compatibility Strategy

- **Default path**: Sync Injector remains the primary API.
- **Async path**: AsyncInjector is optional and explicit.
- **Fallback**: Provide an executor-backed `to_thread` shim on Python 3.6-3.8; any shared backport
  must follow [ADR-008](adr-008-backports-integration.md).

______________________________________________________________________

## Alternatives

| Option                 | Assessment                           | Conclusion  |
| ---------------------- | ------------------------------------ | ----------- |
| Sync-only              | Insufficient for I/O-heavy workloads | Not adopted |
| Third-party event loop | Added dependency and complexity      | Not adopted |

______________________________________________________________________

## References

- **[ADR-008](adr-008-backports-integration.md)**: Backports integration
- **[ADR-012](adr-012-thread-safety.md)**: Thread safety strategy
- **[ADR-013](adr-013-progressive-compilation.md)**: Progressive compilation

______________________________________________________________________

## Appendix

### Design Prototypes - Representative Examples

#### AsyncInjector Sketch - Illustrative Only

```python
import asyncio
import functools
from typing import Any, Callable, Dict

from di_effect_core.result.base import Result

try:
    from asyncio import to_thread  # Python 3.9+
except ImportError:

    async def to_thread(fn: Callable[..., Any], *args: Any, **kwargs: Any) -> Any:
        loop = asyncio.get_event_loop()
        call = functools.partial(fn, *args, **kwargs)
        return await loop.run_in_executor(None, call)


class AsyncInjector:
    def __init__(self) -> None:
        self._registry: Dict[Any, Any] = {}

    async def resolve(self, dep_key) -> Any:
        """Resolve a single dependency (sync factories use to_thread)."""
        # Registry/scope integration omitted for brevity.
        reg = self._registry[dep_key]
        if asyncio.iscoroutinefunction(reg.factory):
            return await reg.factory()
        return await to_thread(reg.factory)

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
- The to_thread shim is local (see
  [`di_effect_core.concurrency.asyncio`](../../../packages/di-effect-core/src/di_effect_core/concurrency/asyncio.py))
  and avoids extra dependencies.

______________________________________________________________________

## Version History

| Version | Date       | Change                                       |
| ------- | ---------- | -------------------------------------------- |
| 2.3     | 2026-02-28 | Doc maintenance: update Result import paths. |
| 2.2     | 2026-01-26 | Rename deps node ids to providers in diagram |
| 1.0     | 2026-01-21 | Initial async direction                      |
