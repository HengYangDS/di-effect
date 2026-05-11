---
Status: stable
Date: 2026-04-14
---

# Concurrency Model

- **Status**: Active
- **Last Updated**: 2026-03-24
- **Reference map**: [Architecture Layers and Concurrency](../architecture-layers.md)
- **Back**: [Architecture Layers and Concurrency](../architecture-layers.md)

## Concurrency Model

> **Section Goal**: Introduce the three-tier concurrency design from single-threaded to
> multi-threaded to async.

### Three-tier architecture - ADR-012, ADR-010

#### Tier 1: Injector (single-threaded)

- Default option
- No lock overhead
- Use for CLI tools and single-request scripts

#### Tier 2: ThreadSafeInjector (multi-threaded)

- Lock-free reads, Scope writes locked
- ScopeManager uses `threading.Lock`
- ~5% overhead (depends on write ratio)
- Use for Flask/Django, thread-pool jobs

#### Tier 3: AsyncInjector (async)

- `asyncio.gather` for concurrent resolution
- Scope writes use locks
- Core `run_sync_callable` helper for sync factories
- Use for FastAPI, aiohttp, async orchestration

#### Choosing a concurrency strategy

**Decision tree**:

- **CLI / single-threaded scripts** -> `Injector` (default)
- **Multi-threaded web (Flask/Django)** -> `ThreadSafeInjector`
- Singleton/Request/Session writes are Scope-locked
- Transient is lock-free
- **Async web (FastAPI/aiohttp)** -> `AsyncInjector`
- `asyncio.gather` concurrent resolution
- Scope writes locked

#### Tier 1: Injector - single-threaded

**Implementation**:

```python
from typing import Type, TypeVar

from di_effect_core.exceptions.resolution.missing import DependencyNotFoundError

T = TypeVar("T")


class Injector:
    def resolve(self, dep_type: Type[T]) -> T:
        reg = self._registry.get(dep_type)
        if reg is None:
            raise DependencyNotFoundError(dep_type, [], self._registry)

        # ScopeManager handles instance cache and lifecycle
        return self._scope.get_instance(dep_type, reg)
```

**Characteristics**:

- No lock overhead
- Fastest performance
- Not multi-threaded-safe

#### Tier 2: ThreadSafeInjector - multi-threaded

**Implementation** (ADR-012: Scope writes locked):

```python
import threading

from di_effect_core.injector.variants.core import Injector
from di_effect_core.scope.manager import ScopeManager


class ThreadSafeInjector(Injector):
    def __init__(self) -> None:
        super().__init__()
        # ThreadSafeInjector only configures a thread-safe Scope
        self._scope = ScopeManager(
            self._registry.get_global_version(), lock=threading.Lock()
        )
```

**Characteristics**:

- Thread-safe (Scope writes locked)
- Lock-free reads (immutable structure + copy-on-write)
- ~5% overhead (depends on write ratio)

**Use cases**:

- Flask/Django (multi-threaded WSGI)
- Background thread pool jobs
- Medium concurrency (< 100 threads)

#### Tier 3: AsyncInjector - async

**Implementation** (ADR-010):

```python
import asyncio
from typing import Any, Callable, Dict, Mapping, Type, TypeVar

from di_effect_core.concurrency.asyncio import run_sync_callable  # core helper
from di_effect_core.exceptions.resolution.missing import DependencyNotFoundError
from di_effect_core.registry.core import Registry
from di_effect_core.scope.manager import ScopeManager

T = TypeVar("T")


class AsyncInjector:
    def __init__(self) -> None:
        self._registry = Registry()
        self._scope = ScopeManager(
            self._registry.get_global_version(), lock=asyncio.Lock()
        )

    async def _call_factory(self, factory: Callable[[], Any]) -> Any:
        if asyncio.iscoroutinefunction(factory):
            return await factory()
        return await run_sync_callable(factory)

    async def resolve(self, dep_type: Type[T]) -> T:
        reg = self._registry.get(dep_type)
        if reg is None:
            raise DependencyNotFoundError(dep_type, [], self._registry)
        return await self._scope.get_instance_async(dep_type, reg, self._call_factory)

    async def resolve_all(self, dep: Mapping[str, Type]) -> Dict[str, Any]:
        """Concurrent resolution."""
        items = sorted(dep.items(), key=lambda item: item[0])
        resolved_values = await asyncio.gather(*[self.resolve(t) for _name, t in items])
        return {name: value for (name, _), value in zip(items, resolved_values)}
```

**Characteristics**:

- Full async support
- `asyncio.gather` concurrent resolution (speedup targets in
  [Benchmark Guide](../../guides/perf/benchmarks.md))
- repo-owned `run_sync_callable` helper for sync factories; no compat shim surface
- Non-blocking event loop

**Use cases**:

- FastAPI / Starlette
- aiohttp
- Async orchestration
- High concurrency (> 1000 connections)

#### Concurrency model comparison

| Model                | Resolution cost | Concurrency     | Use cases        |
| -------------------- | --------------- | --------------- | ---------------- |
| Injector             | Baseline        | Single-threaded | CLI, scripts     |
| ThreadSafeInjector   | Slight          | Medium (\<100)  | Flask, Django    |
| AsyncInjector        | Slight          | High (>1000)    | FastAPI, aiohttp |
| AsyncInjector.gather | I/O benefit     | Very high       | I/O-heavy        |
