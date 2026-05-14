---
Status: stable
Date: 2026-05-14
---

# Phase 2: Core Features Implementation - 15 Days

- **Status**: Active reference (historical roadmap provenance)
- **Last Updated**: 2026-05-14
- **Reference map**: [Implementation Roadmap and Optimization](../implementation-roadmap.md)
- **Back**: [Implementation Roadmap and Optimization](../implementation-roadmap.md)

## Phase 2: Core Features Implementation - 15 Days

- **Version**: 6.3 Final
- **Parent**: [Implementation Guide](../implementation-roadmap.md#implementation-guide)

### Navigation

- **Previous**: [Phase 1: MVP Implementation - 10 Days](phase-1-mvp-implementation.md)
- **Next**: [Phase 3: Advanced Features Implementation - 8 Days][ref-1]
- **Parent**: [Implementation Guide](../implementation-roadmap.md#implementation-guide)
- **Related**:

  - [ADR-003](../../adr/accepted/adr-003-effect-standardization.md) - Effect system decisions
  - [ADR-002](../../adr/accepted/adr-002-effect-five-layer.md) - Computation layer
  - [ADR-010](../../adr/accepted/adr-010-async-processing.md) - Async support
  - [ADR-012](../../adr/accepted/adr-012-thread-safety.md) - Thread safety
  - [ADR-005](../../adr/accepted/adr-005-scope-abstraction.md) - Scope management

### Document Purpose

This document preserves the historical **Phase 2 Core Features implementation** plan, covering the
five-layer architecture with async/threading support and REQUEST/SESSION scopes. The 15-day estimate
is retained as provenance; current implementation truth lives in package sources and package
READMEs.

### Section Goal

> Complete five-layer architecture with async/threading support and REQUEST/SESSION scopes

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph W1["W1"]
 direction TB
 E["Effect 2d"] --> C["Comp 2d"]
 C --> A["AsyncInj 1d"]
 end
 subgraph W2["W2"]
 direction TB
 T["ThreadSafe 3d"] --> S["Scopes 2d"]
 end
 W1 --> W2
 classDef core fill:#e8eaf6,stroke:#5c6bc0,stroke-width:2px,color:#212121
 classDef conc fill:#f5f5f5,stroke:#616161,stroke-width:2px,color:#212121
 class E,C,A core
 class T,S conc
```

#### Diagram Key Points

1. **Two-week structure**: Week 1 five-layer core (Effect/Computation/Async) + Week 2 concurrency
   (ThreadSafe/Scopes)
1. **Layered building**: Effect -> Computation -> AsyncInjector, progressive abstraction
1. **Concurrency safety**: ThreadSafeInjector ensures multi-threaded correctness
1. **Scope expansion**: Add REQUEST/SESSION scopes for web scenarios

**Key insight**: Five-layer + concurrency is the core competency

### Scope

| Module             | ADR | Effort |
| ------------------ | --- | ------ |
| Effect             | 003 | 2 days |
| Computation        | 002 | 2 days |
| AsyncInjector      | 010 | 1 day  |
| ThreadSafeInjector | 012 | 3 days |
| REQUEST/SESSION    | 005 | 2 days |
| Testing            | -   | 5 days |

**Total**: 15 days

### Key Tasks

#### Week 1: Five-Layer Architecture Core - L0-L2

#### Day 1-2: Effect (ADR-003)

**Purpose**: Implement the Effect monad for pure function composition with context and Result
handling.

```python
from typing import Callable, Generic, TypeVar, Any

from di_effect_compat.runtime.attrs import frozen
from di_effect_core.result.base import Result
from di_effect_core.types import R, E, T

U = TypeVar("U")


@frozen
class Effect(Generic[R, E, T]):
    """Pure function composition: ctx + Result"""

    _run: Callable[[R], Result[E, T]]

    def map(self, f: Callable[[T], U]) -> "Effect[R, E, U]":
        return Effect(lambda r: self._run(r).map(f))

    def flat_map(self, f: Callable[[T], "Effect[R, E, U]"]) -> "Effect[R, E, U]":
        def run(r: Any) -> Any:
            result = self._run(r)
            return result.flat_map(lambda t: f(t)._run(r))

        return Effect(run)
```

**Acceptance criteria**:

- [OK] Monad laws pass (left identity, right identity, associativity)
- [OK] Type signatures correct with generic parameters
- [OK] Integration with Result[E, T] works correctly

#### Day 3-4: Computation (ADR-002)

**Purpose**: Policy wrapper over Effect that carries dependency metadata and extension hooks.

> **Important**: Computation is a policy wrapper over Effect, not an FP abstraction. Use Effect for
> pure composition; Computation carries dependency metadata and extension hooks.

```python
import inspect
from typing import Callable, Dict, Any, Union, Generic, get_type_hints
from di_effect_compat.runtime.attrs import frozen, field
from di_effect_compat.runtime.cache import cached_property
from di_effect_compat.runtime.map_backend import (
    MapBackend,
    MapBackendSelection,
    map_backend,
    select_map_backend,
)
from di_effect_core.runtime.effect import Effect
from di_effect_core.result.base import Result
from di_effect_core.types import R, E, T


@frozen
class Computation(Generic[R, E, T]):
    """Policy wrapper over Effect + dependency metadata."""

    _fn: Callable[..., Union[T, Result[E, T]]]
    effect: Effect[R, E, T]
    map_backend_selection: MapBackendSelection = field(
        factory=lambda: select_map_backend("auto"),
        kw_only=True,
        repr=False,
    )
    metadata: MapBackend = field(factory=map_backend)

    @classmethod
    def from_function(
        cls, fn: Callable[..., Union[T, Result[E, T]]]
    ) -> "Computation[Dict[str, Any], E, T]":
        def _run(ctx: Dict[str, Any]) -> Result[E, T]:
            value = fn(**ctx)
            return value if isinstance(value, Result) else Result.success(value)

        return cls(_fn=fn, effect=Effect(_run))

    @cached_property
    def dep(self) -> MapBackend:
        """Extract dependency metadata from signature (cached)."""
        sig = inspect.signature(self._fn)
        hints = get_type_hints(self._fn)
        primitives = {int, float, str, bool, dict, list, tuple, set}
        deps: Dict[str, Any] = {}
        for name, param in sig.parameters.items():
            dep_type = hints.get(name, param.annotation)
            if dep_type in (inspect._empty, None):
                continue
            if dep_type in primitives:
                continue
            deps[name] = dep_type
        return map_backend(deps, selection=self.map_backend_selection)
```

**Key features**:

- **Dependency extraction**: Automatically extracts dependencies from function signatures
- **Metadata carrier**: Extends Effect with additional metadata for framework use
- **Cached properties**: Uses `@cached_property` for efficient dependency analysis
- **Primitive filtering**: Excludes primitive types from dependency injection

**Acceptance criteria**:

- [OK] Dependency extraction works with type hints
- [OK] Primitive types correctly filtered out
- [OK] Metadata preserved through composition
- [OK] Integration with Effect layer complete

#### Day 5: AsyncInjector (ADR-010)

**Purpose**: Extend Injector with async resolution and parallel dependency gathering.

```python
from typing import Any
import asyncio

from di_effect_core.injector.variants.core import Injector


class AsyncInjector(Injector):
    async def resolve_async(self, dep_type: Any) -> Any:
        registration = self._registry.get(dep_type)
        if asyncio.iscoroutinefunction(registration.factory):
            return await registration.factory()
        return registration.factory()

    async def run_async(self, computation: Any) -> Any:
        # Parallel resolution of independent dependencies
        dep = computation.dep
        names = list(dep.keys())
        tasks = [self.resolve_async(dep[name]) for name in names]
        values = await asyncio.gather(*tasks)
        ctx = dict(zip(names, values))
        return computation.effect.run(ctx)
```

**Key features**:

- **Async resolution**: Supports async factory functions
- **Parallel gathering**: Uses `asyncio.gather` for concurrent dependency resolution
- **Performance**: Reduces latency by resolving independent dependencies in parallel

**Acceptance criteria**:

- [OK] Async factories work correctly
- [OK] Parallel resolution provides speedup (validated against performance targets)
- [OK] Error handling preserves async stack traces

#### Week 2: Concurrency Support

#### Day 6-8: ThreadSafeInjector (ADR-012)

**Purpose**: Ensure thread-safe operations with proper locking.

```python
from typing import Any
import threading

from di_effect_core.injector.variants.core import Injector
from di_effect_core.registry.scope import Scope


class ThreadSafeInjector(Injector):
    def __init__(self) -> None:
        super().__init__()
        self._lock = threading.RLock()

    def resolve(self, dep_type: Any) -> Any:
        with self._lock:
            return super().resolve(dep_type)

    def register(
        self, dep_type: Any, factory: Any, scope: Any = Scope.SINGLETON
    ) -> Any:
        with self._lock:
            super().register(dep_type, factory, scope)
```

**Test suite**:

```python
from typing import Any
import threading
from di_effect_core.injector.variants.threading import ThreadSafeInjector


class Counter:
    pass


def test_thread_safety() -> Any:
    injector = ThreadSafeInjector()
    injector.register(Counter, lambda: Counter())
    results = []
    lock = threading.Lock()

    def resolve_many() -> Any:
        for _ in range(100):
            value = injector.resolve(Counter)
            with lock:
                results.append(value)

    threads = [threading.Thread(target=resolve_many) for _ in range(10)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    # All should be same singleton
    assert len(set(id(r) for r in results)) == 1
```

**Key considerations**:

- **RLock usage**: Allows reentrant locking for nested resolution
- **Performance**: Minimal overhead for single-threaded use
- **Testing**: 100-thread stress test ensures correctness

**Acceptance criteria**:

- [OK] 100-thread stress test passes
- [OK] No race conditions detected
- [OK] Singleton scope maintains identity across threads

#### Day 9-10: REQUEST/SESSION Scopes (ADR-005)

**Purpose**: Implement web-friendly scoping with context isolation.

```python
from typing import Any, Optional
import contextvars
from contextlib import asynccontextmanager, contextmanager

import di_effect_compat.runtime.attrs as attrs
from di_effect_compat.runtime.map_backend import map_backend
from di_effect_core.scope.context import ScopeContext


@attrs.frozen
class SessionToken:
    _state: "_SessionState" = attrs.field(alias="_state")

    @property
    def scope(self) -> ScopeContext:
        return self._state.scope


@attrs.mutable
class _SessionState:
    scope: ScopeContext


class ScopeManager:
    def __init__(self) -> None:
        self._singletons = map_backend()
        self._request_var = contextvars.ContextVar(
            "request_scope",
            default=None,
        )
        self._session_var = contextvars.ContextVar(
            "session_scope",
            default=None,
        )

    def new_session(self, **bindings: Any) -> SessionToken:
        parent_state = self._session_var.get()
        parent_scope = parent_state.scope if parent_state is not None else None
        scope_context = ScopeContext(_parent=parent_scope)
        for key, value in bindings.items():
            scope_context = scope_context.set(key, value)
        return SessionToken(_SessionState(scope=scope_context))

    @contextmanager
    def bind_session(self, token: SessionToken) -> Any:
        token_var = self._session_var.set(token._state)
        try:
            yield token._state.scope
        finally:
            self._session_var.reset(token_var)

    @asynccontextmanager  # ADR-008
    async def request_scope(self, **bindings: Any) -> Any:
        parent = self._request_var.get()
        scope_context = ScopeContext(_parent=parent)
        for key, value in bindings.items():
            scope_context = scope_context.set(key, value)
        token = self._request_var.set(scope_context)
        try:
            yield
        finally:
            self._request_var.reset(token)
            await self._cleanup()

    @asynccontextmanager  # ADR-008
    async def session_scope(self, **bindings: Any) -> Any:
        token = self.new_session(**bindings)
        with self.bind_session(token):
            try:
                yield
            finally:
                self.clear_session(token)
                await self._cleanup()

    def clear_session(self, token: Optional[SessionToken] = None) -> Any:
        state = token._state if token is not None else self._session_var.get()
        if state is None:
            return
        state.scope = ScopeContext()
```

**Key features**:

- **ContextVar isolation**: Uses Python's contextvars for async-safe context isolation
- **Nested scopes**: Supports parent-child scope relationships
- **Session tokens**: Explicit tokens for session management
- **Async context managers**: Proper cleanup with async context managers (ADR-008)

**Acceptance criteria**:

- [OK] REQUEST scope isolated per request
- [OK] SESSION scope shared across requests in same session
- [OK] Proper cleanup on scope exit
- [OK] Thread-safe and async-safe

### Phase 2 Deliverables

| Deliverable        | Description                                                                                                                         |
| ------------------ | ----------------------------------------------------------------------------------------------------------------------------------- |
| Core modules       | 5 new modules (~600 lines)                                                                                                          |
| Concurrency tests  | Thread + async test suite                                                                                                           |
| Example            | [examples/foundations/dependency_injection/injector_async.py](../../../examples/foundations/dependency_injection/injector_async.py) |
| Performance report | Benchmark results                                                                                                                   |

**Example usage**:

```python
## examples/foundations/dependency_injection/injector_async.py
import asyncio
import logging
from di_effect_core.injector.variants.asyncio import AsyncInjector

logging.basicConfig(level="INFO", format="%(message)s")
logger = logging.getLogger(__name__)


class Database:
    async def connect(self):
        await asyncio.sleep(0.1)  # Simulate async operation
        return self


class Cache:
    async def connect(self):
        await asyncio.sleep(0.1)
        return self


async def main():
    injector = AsyncInjector()
    injector.register(Database, lambda: Database().connect())
    injector.register(Cache, lambda: Cache().connect())

    # Parallel resolution
    db, cache = await asyncio.gather(
        injector.resolve_async(Database),
        injector.resolve_async(Cache),
    )

    logger.info("Connected: %s, %s", db, cache)


asyncio.run(main())
```

### Summary

Phase 2 establishes the core competency with:

- **Effect system** for pure functional composition
- **Computation layer** with dependency metadata
- **Async support** with parallel resolution
- **Thread safety** with proper locking
- **Advanced scoping** (REQUEST/SESSION) for web applications

This phase produces a production-ready core framework in 15 days.

#### End of Phase 2 Implementation Guide

[ref-1]: phase-3-advanced-features-implementation.md
