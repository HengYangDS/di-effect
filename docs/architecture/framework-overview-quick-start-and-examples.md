---
Status: stable
Date: 2026-04-14
---

# Framework Overview - Quick Start and Examples

- **Status**: Active
- **Last Updated**: 2026-03-27
- **Reference map**: [Framework Overview](framework-overview.md)
- **Back**: [Framework Overview](framework-overview.md)
- **Purpose**: Detailed onboarding, runnable examples, FAQ, and appendix material extracted from the
  top-level overview.

---

## Quick Start Guide

- **Document Series**: 00 Overview (Part 1/2)
- **Next**: [Examples and FAQ](#examples-and-faq)
- **Reading Time**: 20 minutes

### Section Index

This document is split into focused sections:

- Quick Navigation
- Table of Contents
- Minimal Onboarding Path (Week 1)
- Why This Framework
- Core Concepts
- Quick Start
- ADR Decision Summary
- API Reference
- Next Steps

For cross-links and navigation, use the section index above.

---

## Examples and FAQ

- **Document Series**: 00 Overview (Part 2/2)
- **Previous**: [Quick Start Guide](#quick-start-guide)
- **Next**: [Architecture Layers and DSL](architecture-layers.md) - Layers and DSL design
- **Reading Time**: 25 minutes

### This Document Covers

- [End-to-End Examples](#end-to-end-examples)
- [Performance Characteristics](#performance-characteristics)
- [FAQ](#faq)
- [Next Steps](#next-steps)

### Target Audience

Developers who have finished the quick start and want real-world examples and common questions.

### Prerequisites

- Read [Quick Start Guide](#quick-start-guide)
- Understand basic DI and Effect concepts

**Note on output in examples**: These samples return or collect data objects rather than printing.
In production:

- Use structured logging: `logger.info('event_name', **data.to_dict())`
- Or return framework data objects like `GraphStatistics`, `BenchmarkResult`
- See [ADR-011: Observability Strategy](../adr/accepted/adr-011-observability-strategy.md)

### End-to-End Examples

Moved to [Examples and FAQ Appendix](#examples-and-faq-appendix).

### Performance Characteristics

> **Section Goal**: Understand performance behavior and optimization guidance.

#### Benchmark Results

| Scenario                                                                                | Performance        | Comparison                                                  |
| --------------------------------------------------------------------------------------- | ------------------ | ----------------------------------------------------------- |
| DI resolution (not compiled)                                                            | Baseline           | Baseline                                                    |
| DI resolution (compiled, [ADR-013](../adr/accepted/adr-013-progressive-compilation.md)) | Faster             | Targets in [Benchmark Guide](../guides/perf/benchmarks.md)  |
| Compilation overhead (one-time)                                                         | Workload-dependent | Measure via [Benchmark Guide](../guides/perf/benchmarks.md) |
| AsyncInjector concurrent resolution                                                     | Faster             | I/O overlap benefit                                         |
| Effect.map chain (10 steps)                                                             | In-memory          | Measure via [Benchmark Guide](../guides/perf/benchmarks.md) |
| ThreadSafeInjector overhead                                                             | Bounded            | Measure via [Benchmark Guide](../guides/perf/benchmarks.md) |

#### Memory Usage

```text
Injector:
- Registry: O(N) entries (dependency count)
- DependencyGraph: O(N + E) nodes/edges (structural sharing via pyrsistent)
- Compilation cache: O(F) plans (function count)

Rule of thumb: memory is proportional to graph size and plan count; measure in your environment.
Targets and sample workloads live in [Benchmark Guide](../guides/perf/benchmarks.md).
```

#### Optimization Suggestions

1. **Use compilation**: enable `auto_compile=True` by default
1. **Choose scope wisely**: Database -> SINGLETON; Request -> TRANSIENT; RequestContext -> REQUEST;
   TenantState -> SESSION.
1. **AsyncInjector**: use `asyncio.gather` for I/O-bound workloads
1. **Avoid overusing DI**: simple functions do not need DI

### FAQ

Moved to [Examples and FAQ Appendix](#examples-and-faq-appendix).

### Next Steps

> **Section Goal**: Plan the learning path and ways to contribute.

#### Deepen Understanding

1. **Architecture**: Read [Architecture Layers and DSL](architecture-layers.md) and
   [Module Dependencies and Extensions][ref-1]. Focus: five-layer architecture, three-tier
   concurrency model, DependencyGraph algorithms.
1. **Type system**: Read [Core Type System Specification](type-system.md) and
   [Supporting Types](type-system/computation-injector-and-supporting-types.md). Focus: Monad law
   validation, generic constraints, variance rules.
1. **Implementation**: Read
   [Core Type Implementation](implementation-reference/core-type-implementation.md) +
   [Dependency Injection System Implementation][ref-2] +
   [Utility Implementations](implementation-reference/utility-implementations.md). Focus: core
   algorithms, optimization techniques, edge case handling.

#### Implementation Guide

See [Implementation Guide](implementation-roadmap.md):

**Phase 1 (1-2 weeks)**: Core DI + Effect

- Injector + Effect + Computation
- Basic dependency resolution
- Unit tests

**Phase 2 (2-3 weeks)**: Concurrency + compilation

- ThreadSafeInjector + AsyncInjector
- Progressive compilation
- Performance testing

**Phase 3 (1-2 weeks)**: Advanced features

- Lazy[T] + cycle detection
- Global cache
- Plugin system

#### Contribute

Development happens in the `di-effect` monorepo. Clone the repo and enter it, then:

Canonical development commands: [ENV-01](../guides/reference/runbook-registry.md),
[ENV-03](../guides/reference/runbook-registry.md),
[ENV-12](../guides/reference/runbook-registry.md),
[RUN-10](../guides/reference/runbook-registry.md), and
[RUN-90](../guides/reference/runbook-registry.md).

```bash
## Reconcile the canonical host env
ENV-01

## Refresh pinned dev dependencies
ENV-03

## Optional: editable core package
ENV-12

## Run tests
RUN-10 --pytest-args tests/

## Type checking
RUN-90
```

### ADR Quick Index

Moved to [Examples and FAQ Appendix](#examples-and-faq-appendix).

### Glossary

Moved to [Examples and FAQ Appendix](#examples-and-faq-appendix).

---

## End-to-End Examples

> **Section Goal**: Understand usage in web apps, testing, and multi-threading through concrete
> examples.

### Example Scripts (runnable)

- [`examples/foundations/dependency_injection/injector_basics.py`][ref-3]: minimal sync Injector
  flow.
- [`examples/foundations/dependency_injection/injector_async.py`][ref-4]: AsyncInjector concurrency
  example.
- Full list: [Examples Index](../../examples/README.md).

#### Web App - FastAPI + AsyncInjector

```python
from typing import Any
from fastapi import FastAPI
from di_effect_core.injector.variants.asyncio import AsyncInjector
from di_effect_core.runtime.di import di
from di_effect_core.markers.injection import Inject, Param
from di_effect_core.registry.scope import Scope
from di_effect_core.result.base import Result


class _PoolConn:
    async def __aenter__(self) -> Any:
        return self

    async def __aexit__(self, exc_type: Any, exc: Any, tb: Any) -> Any:
        return False

    async def fetch(self, sql: str) -> Any:
        return []


class _Pool:
    def acquire(self) -> _PoolConn:
        return _PoolConn()


def create_pool() -> _Pool:
    return _Pool()


class aioredis:
    class Redis:
        async def get(self, key: str) -> Any:
            return None

        async def set(self, key: str, value: Any, ttl: int = None) -> Any:
            return None


## Create async injector
async_injector = AsyncInjector()


## Database connection pool
class Database:
    def __init__(self) -> None:
        self.pool = create_pool()

    async def query(self, sql: str) -> Any:
        async with self.pool.acquire() as conn:
            return await conn.fetch(sql)


async_injector.register(Database, lambda: Database(), Scope.SINGLETON)


## Cache
class Cache:
    def __init__(self) -> None:
        self.client = aioredis.Redis()

    async def get(self, key: str) -> Any:
        return await self.client.get(key)

    async def set(self, key: str, value: Any, ttl: int = None) -> Any:
        await self.client.set(key, value, ttl=ttl)


async_injector.register(Cache, lambda: Cache(), Scope.SINGLETON)


## Business logic
@di.injectable
async def get_user_orders(
    user_id: Param[int],
    db: Inject[Database],
    cache: Inject[Cache],
) -> Result[Exception, list]:
    # Check cache
    cached = await cache.get(f"orders:{user_id}")
    if cached:
        return Result.success(cached)

    # Query database
    try:
        orders = await db.query(f"SELECT * FROM orders WHERE user_id={user_id}")
        await cache.set(f"orders:{user_id}", orders, ttl=3600)
        return Result.success(orders)
    except Exception as e:
        return Result.failure(e)


## FastAPI route
app = FastAPI()


@app.get("/users/{user_id}/orders")
async def orders_endpoint(user_id: int) -> Any:
    # AsyncInjector resolves db and cache concurrently
    result = await async_injector.run(get_user_orders, user_id=user_id)

    if result.is_success():
        return {"orders": result.value}
    else:
        return {"error": result.error}, 500
```

Note: Redis cache backends can be Redis-protocol engines (for example, Dragonfly) when you stay
within core Redis commands.

#### Testing - Override Injection

```python
from typing import Any
import pytest
from unittest.mock import AsyncMock
from di_effect_core.injector.variants.asyncio import AsyncInjector
from di_effect_core.markers.injection import Inject, Param
from di_effect_core.result.base import Result


class Database:
    async def query(self, user_id: int) -> list:
        raise NotImplementedError("Provide a concrete async database")


class Cache:
    async def get(self, key: str) -> object:
        raise NotImplementedError("Provide a concrete cache backend")

    async def set(self, key: str, value: object) -> None:
        raise NotImplementedError("Provide a concrete cache backend")


async def get_user_orders(
    user_id: Param[int],
    db: Inject[Database],
    cache: Inject[Cache],
) -> Result[Exception, list]:
    cached = await cache.get(f"orders:{user_id}")
    if cached is not None:
        return Result.success(cached)
    rows = await db.query(user_id)
    await cache.set(f"orders:{user_id}", rows)
    return Result.success(rows)


@pytest.mark.asyncio
async def test_get_user_orders() -> Any:
    # Create test injector
    test_di = AsyncInjector()

    # Mock dependencies
    mock_db = AsyncMock(spec=Database)
    mock_db.query.return_value = [{"id": 1, "item": "laptop"}]

    mock_cache = AsyncMock(spec=Cache)
    mock_cache.get.return_value = None

    test_di.register(Database, lambda: mock_db)
    test_di.register(Cache, lambda: mock_cache)

    # Run test
    result = await test_di.run(get_user_orders, user_id=1)

    # Assertions
    assert result.is_success()
    assert result.value == [{"id": 1, "item": "laptop"}]

    # Verify calls
    mock_cache.get.assert_called_once_with("orders:1")
    mock_db.query.assert_called_once_with(1)
    mock_cache.set.assert_called_once_with("orders:1", [{"id": 1, "item": "laptop"}])
```

#### Circular Dependency Handling - Lazy[T]

```python
from di_effect_core.injector.variants.core import Injector
from di_effect_core.runtime.lazy import Lazy
from di_effect_core.markers.injection import Inject

injector = Injector()


## Problem: A -> B, B -> A (cycle)
class ServiceA0:
    def __init__(self, b: "ServiceB0") -> None:
        self.b = b


class ServiceB0:
    def __init__(self, a: ServiceA0) -> None:
        self.a = a


## Direct registration raises DependencyCycleError
## injector.register(ServiceA0, lambda: ServiceA0(injector.resolve(ServiceB0)))
## injector.register(ServiceB0, lambda: ServiceB0(injector.resolve(ServiceA0)))


## Use Lazy[T] to break the cycle
class ServiceA:
    def __init__(self, b: Lazy[Inject["ServiceB"]]) -> None:  # Lazy loading
        self._b = b

    @property
    def b(self) -> "ServiceB":
        return self._b.get()  # Deferred resolution


class ServiceB:
    def __init__(self, a: Inject[ServiceA]) -> None:
        self.a = a


## Register
injector.register(
    ServiceA,
    lambda: ServiceA(Lazy(ServiceB, lambda: injector.resolve(ServiceB))),
)
injector.register(ServiceB, lambda: ServiceB(injector.resolve(ServiceA)))
## Lazy edges are not treated as cycles
```

#### Multi-Threading - ThreadSafeInjector

```python
import threading
from typing import List, Any

from di_effect_core.runtime.di import di
from di_effect_core.markers.injection import Inject, Param
from di_effect_core.registry.scope import Scope
from di_effect_core.result.base import Result
from di_effect_core.injector.variants.threading import ThreadSafeInjector


class PostgresDB:
    def query(self, sql: str) -> Any:
        return []


@di.injectable
def get_user_orders_sync(
    user_id: Param[int],
    db: Inject[PostgresDB],
) -> Result[Exception, List[object]]:
    try:
        return Result.success(db.query(f"SELECT * FROM orders WHERE user_id={user_id}"))
    except Exception as exc:
        return Result.failure(exc)


## Flask/Django scenario
injector = ThreadSafeInjector()  # Thread-safe version

## Register (same as Injector); choose an explicit scope for clarity
## Shared singletons must be thread-safe if accessed by multiple threads
injector.register(PostgresDB, lambda: PostgresDB(), scope=Scope.SINGLETON)

## Concurrent calls (sync handler, for example get_user_orders_sync)

results = []
results_lock = threading.Lock()


def worker() -> Any:
    result = injector.run(get_user_orders_sync, user_id=1)
    with results_lock:
        results.append(result)


threads = [threading.Thread(target=worker) for _ in range(10)]
for t in threads:
    t.start()
for t in threads:
    t.join()

## ThreadSafeInjector serializes registry mutations and scope writes; concurrent runs are safe.
```

#### App-Layer Minimization - Enterprise

For minimal application code with strong testability and deterministic behavior:

- Patterns SSOT: [Application-Layer Minimization Patterns - SSOT][ref-5]
- Canonical examples:
  [Core Code Examples - Application Patterns](../guides/usage/application-patterns.md)

---

## FAQ

> **Section Goal**: Answer common questions about the framework.

### When should I use Effect vs returning Result directly?

**Use Effect**:

- Need compositional orchestration (map, flat_map)
- Need explicit dependency context
- Lazy execution and testable composition

**Return Result directly**:

- Simple logic with low composition needs
- Clear success/failure boundary
- No dependency context injection

#### How does DI handle cycles?

**Detection**: Detected at registration time, raises DependencyCycleError immediately.

**Solutions**:

```python
## Option 1: Lazy[T]
from di_effect_core.runtime.lazy import Lazy
from di_effect_core.markers.injection import Inject


class B:
    pass


class AWithLazy:
    def __init__(self, b: Lazy[Inject[B]]) -> None:
        self._b = b


## Option 2: Refactor to remove the cycle
class SharedService:
    pass


class ANoCycle:
    def __init__(self, shared: Inject[SharedService]) -> None:
        self.shared = shared
```

#### Which injector should I choose?

| Scenario                           | Choose             |
| ---------------------------------- | ------------------ |
| CLI tools, single-threaded scripts | Injector           |
| Flask/Django (WSGI)                | ThreadSafeInjector |
| FastAPI/aiohttp                    | AsyncInjector      |

#### How large is the overhead?

- **DI resolution**: baseline (not compiled), targets in
  [Benchmark Guide](../guides/perf/benchmarks.md) (compiled)
- **Compilation cost**: one-time and low (depends on dependency graph size)
- **Effect cost**: in-memory scale (linear to chain length); measure with performance-target micro
  measurements

**Conclusion**: Compare DI overhead against your real workload and confirm with
[Benchmark Guide](../guides/perf/benchmarks.md).

#### How do I debug resolution issues?

```python
## Enable tracing via hooks (extension-only)
from di_effect_core.hooks.core import get_global_hooks
from di_effect_observability.plugins.opentelemetry import OpenTelemetryPlugin
from di_effect_core.injector.variants.core import Injector

get_global_hooks().register(OpenTelemetryPlugin())
injector = Injector()

## Inspect dependency graph
mermaid = injector.dependency_graph.to_mermaid()
## graph TD
## UserService --> Database
## UserService --> Cache

## Detailed error info (automatic)
## DependencyNotFoundError:
## Cannot resolve Database
## Path: UserService -> Database
## Suggestion: Did you mean DatabasePool?
```

#### Which Python versions are supported?

- **Supported versions**: Python 3.6-3.13 (via
  [python portability modules](../../packages/di-effect-compat/src/di_effect_compat/))
- **python portability modules**
  ([`di_effect_compat`](../../packages/di-effect-compat/src/di_effect_compat/)

  - metadata):

- `cache`, `cached_property` -> [`di_effect_compat.runtime.cache`][ref-6]
- `singledispatchmethod` -> [`di_effect_compat.runtime.dispatch`][ref-7]
- `asynccontextmanager`, `nullcontext` -> [`di_effect_compat.stdlib.contextlib`][ref-8]
- `importlib.metadata` -> [`di_effect_compat.packaging.distribution`][ref-9]
- `importlib.resources` -> [`di_effect_compat.packaging.resources`][ref-10]

**Continued**:

- `zoneinfo` -> [`di_effect_compat.stdlib.zoneinfo`][ref-11]
- `tomllib` -> [`di_effect_compat.packaging.toml`][ref-12]
- **Notes**:
- `graphlib` uses stdlib import path (older versions depend on graphlib_backport)
- [`run_sync_callable`][ref-13] uses a repo-owned core helper (not a compat shim surface)
- Typing extensions always come from `typing_extensions`
  ([ADR-009](../adr/accepted/adr-009-type-variable-management.md))
- **Type checking**: [RUN-90](../guides/reference/runbook-registry.md#code-quality-local) passes
  100%

#### How do I migrate existing code?

**Incremental migration**:

```python
## Step 1: Create injector
from typing import Any
from di_effect_core.runtime.di import di
from di_effect_core.injector.variants.core import Injector
from di_effect_core.markers.injection import Inject
from di_effect_core.result.base import Result


class Database:
    def ping(self) -> str:
        return "ok"


injector = Injector()

## Step 2: Register existing singletons
existing_db_singleton = Database()
injector.register(Database, lambda: existing_db_singleton)


## Step 3: Convert functions gradually
@di.injectable  # Add decorator
def my_function(db: Inject[Database]) -> Result[Exception, str]:  # Add explicit markers
    # Business logic unchanged
    return Result.success(db.ping())


## Step 4: Replace direct calls with Injector.run
## Old: value = my_function(db)
## New: result = injector.run(my_function); value = result.fold(on_failure, on_success)
```

**Tip**: `unwrap()` raises `UnwrapError` on failure (carries the Result). Use only at boundaries or
in tests; prefer `fold` or combinators (`map`/`flat_map`/`or_else`) in business paths.

#### How does it compare with other DI frameworks?

| Feature                 | di_effect_core          | injector | dependency_injector |
| ----------------------- | ----------------------- | -------- | ------------------- |
| Effect system           | Yes (built-in)          | No       | No                  |
| Async support           | Yes (native)            | No       | Partial             |
| Progressive compilation | Yes                     | No       | No                  |
| Cycle detection         | Yes (registration time) | Runtime  | Runtime             |
| Type safety             | Yes (100%)              | Partial  | Partial             |

---

## ADR Quick Index

**Core architecture**:

- [ADR-001](../adr/accepted/adr-001-immutability.md) - Core Data Structure Immutability
- [ADR-002](../adr/accepted/adr-002-effect-five-layer.md) - Five-Layer Effect Architecture
- [ADR-003](../adr/accepted/adr-003-effect-standardization.md) - Core Effect Type Standardization

**Concurrency model**:

- [ADR-010](../adr/accepted/adr-010-async-processing.md) - Async Injector Architecture
- [ADR-012](../adr/accepted/adr-012-thread-safety.md) - Thread Safety Strategy

**Performance optimization**:

- [ADR-013](../adr/accepted/adr-013-progressive-compilation.md) - Progressive Execution Plan
  Compilation
- [ADR-016](../adr/accepted/adr-016-global-cache.md) - Cross-Injector Global Cache Strategy

**Dependency integration**:

- [ADR-007](../adr/accepted/adr-007-exceptions-implementation.md) - Framework Exceptions Taxonomy
- [ADR-008](../adr/accepted/adr-008-backports-integration.md) - Backports Integration

---

## Glossary

| Term             | Definition                                                            |
| ---------------- | --------------------------------------------------------------------- |
| **DI**           | Dependency Injection (DI)                                             |
| **Effect**       | Pure composition abstraction (ctx + Result)                           |
| **Computation**  | Policy wrapper over Effect + dependency metadata + extension hooks    |
| **Monad**        | Type constructor that satisfies left/right identity and associativity |
| **flat_map**     | Monad flat_map (>>=)                                                  |
| **Result[E, T]** | Sum type (Success/Failure)                                            |
| **Injector**     | Dependency injector (resolver)                                        |
| **Scope**        | Dependency lifecycle strategy                                         |
| **Lazy[T]**      | Lazy proxy (breaks cycles)                                            |

- **Copyright**: (c) 2026 di-effect Project
- **License**: Apache 2.0
- **Maintenance**: Active Development

---

## Examples and FAQ Appendix

- **Document Series**: 00 Overview (Appendix)
- **Parent**: [Examples and FAQ](#examples-and-faq)

### Section Index

This document is split into focused sections:

- [End-to-End Examples](#end-to-end-examples)
- [FAQ](#faq)
- [ADR Quick Index](#adr-quick-index)
- [Glossary](#glossary)

For cross-links and navigation, use the section index above.

[ref-1]: architecture-layers/module-dependencies-and-extensions.md
[ref-10]: ../../packages/di-effect-compat/src/di_effect_compat/packaging/resources.py
[ref-11]: ../../packages/di-effect-compat/src/di_effect_compat/stdlib/zoneinfo.py
[ref-12]: ../../packages/di-effect-compat/src/di_effect_compat/packaging/toml.py
[ref-13]: ../../packages/di-effect-core/src/di_effect_core/concurrency/asyncio.py
[ref-2]: implementation-reference/dependency-injection-system-implementation.md
[ref-3]: ../../examples/foundations/dependency_injection/injector_basics.py
[ref-4]: ../../examples/foundations/dependency_injection/injector_async.py
[ref-5]: ../guides/usage/enterprise-positioning.md#application-layer-minimization-patterns---ssot
[ref-6]: ../../packages/di-effect-compat/src/di_effect_compat/runtime/cache.py
[ref-7]: ../../packages/di-effect-compat/src/di_effect_compat/runtime/dispatch.py
[ref-8]: ../../packages/di-effect-compat/src/di_effect_compat/stdlib/contextlib.py
[ref-9]: ../../packages/di-effect-compat/src/di_effect_compat/packaging/distribution.py
