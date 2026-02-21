# 00.03 - Examples and FAQ Appendix

- **Document Series**: 00 Overview (Appendix)
- **Parent**: [02_EXAMPLES_FAQ.md](02_EXAMPLES_FAQ.md)
- **Status**: Complete
- **Last Updated**: 2026-02-21
- **Reference map**: [../../guides/data-platform/00_INTRO/02_OVERVIEW.md](../../guides/data-platform/00_INTRO/02_OVERVIEW.md) (Dao -> Fa -> Shu -> Yong)

______________________________________________________________________

## 6. End-to-End Examples

> **Section Goal**: Understand usage in web apps, testing, and multi-threading through concrete examples.

### 6.0 Example Scripts (runnable)

- `examples/core/basic_di.py`: minimal sync Injector flow.
- `examples/core/async_di.py`: AsyncInjector concurrency example.
- Full list: `examples/README.md`.

### 6.1 Web App - FastAPI + AsyncInjector

```python
from typing import Any
from fastapi import FastAPI
from di_effect_core.injector.asyncio import AsyncInjector
from di_effect_core.runtime.di import di
from di_effect_core.markers.injection import Inject, Param
from di_effect_core.registry.scope import Scope
from di_effect_core.result.core import Result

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

# 1. Create async injector
async_injector = AsyncInjector()

# 2. Database connection pool
class Database:
    def __init__(self) -> None:
        self.pool = create_pool()

    async def query(self, sql: str) -> Any:
        async with self.pool.acquire() as conn:
            return await conn.fetch(sql)

async_injector.register(Database, lambda: Database(), Scope.SINGLETON)

# 3. Cache
class Cache:
    def __init__(self) -> None:
        self.client = aioredis.Redis()

    async def get(self, key: str) -> Any:
        return await self.client.get(key)

    async def set(self, key: str, value: Any, ttl: int = None) -> Any:
        await self.client.set(key, value, ttl=ttl)

async_injector.register(Cache, lambda: Cache(), Scope.SINGLETON)

# 4. Business logic
@di.injectable
async def get_user_orders(
    user_id: Param[int],
    db: Inject[Database],
    cache: Inject[Cache],
) -> Result[Exception, list]:
    # 1. Check cache
    cached = await cache.get(f"orders:{user_id}")
    if cached:
        return Result.success(cached)

    # 2. Query database
    try:
        orders = await db.query(f"SELECT * FROM orders WHERE user_id={user_id}")
        await cache.set(f"orders:{user_id}", orders, ttl=3600)
        return Result.success(orders)
    except Exception as e:
        return Result.failure(e)

# 5. FastAPI route
app = FastAPI()

@app.get('/users/{user_id}/orders')
async def orders_endpoint(user_id: int) -> Any:
    # AsyncInjector resolves db and cache concurrently
    result = await async_injector.run(get_user_orders, user_id=user_id)

    if result.is_success():
        return {'orders': result.value}
    else:
        return {'error': result.error}, 500
```

Note: Redis cache backends can be Redis-protocol engines (for example, Dragonfly)
when you stay within core Redis commands.

### 6.2 Testing - Override Injection

```python
from typing import Any
import pytest
from unittest.mock import AsyncMock
from di_effect_core.injector.asyncio import AsyncInjector
from di_effect_core.markers.injection import Inject, Param
from di_effect_core.result.core import Result

class Database:
    async def query(self, user_id: int) -> list:
        raise NotImplementedError('Provide a concrete async database')

class Cache:
    async def get(self, key: str) -> object:
        raise NotImplementedError('Provide a concrete cache backend')

    async def set(self, key: str, value: object) -> None:
        raise NotImplementedError('Provide a concrete cache backend')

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
    # 1. Create test injector
    test_di = AsyncInjector()

    # 2. Mock dependencies
    mock_db = AsyncMock(spec=Database)
    mock_db.query.return_value = [{'id': 1, 'item': 'laptop'}]

    mock_cache = AsyncMock(spec=Cache)
    mock_cache.get.return_value = None

    test_di.register(Database, lambda: mock_db)
    test_di.register(Cache, lambda: mock_cache)

    # 3. Run test
    result = await test_di.run(get_user_orders, user_id=1)

    # 4. Assertions
    assert result.is_success()
    assert result.value == [{'id': 1, 'item': 'laptop'}]

    # Verify calls
    mock_cache.get.assert_called_once_with('orders:1')
    mock_db.query.assert_called_once_with(1)
    mock_cache.set.assert_called_once_with('orders:1', [{'id': 1, 'item': 'laptop'}])
```

### 6.3 Circular Dependency Handling - Lazy[T]

```python
from di_effect_core.injector.core import Injector
from di_effect_core.runtime.lazy import Lazy
from di_effect_core.markers.injection import Inject

injector = Injector()

# Problem: A -> B, B -> A (cycle)
class ServiceA0:
    def __init__(self, b: 'ServiceB0') -> None:
        self.b = b

class ServiceB0:
    def __init__(self, a: ServiceA0) -> None:
        self.a = a

# Direct registration raises DependencyCycleError
# injector.register(ServiceA0, lambda: ServiceA0(injector.resolve(ServiceB0)))
# injector.register(ServiceB0, lambda: ServiceB0(injector.resolve(ServiceA0)))

# Use Lazy[T] to break the cycle
class ServiceA:
    def __init__(self, b: Lazy[Inject['ServiceB']]) -> None: # Lazy loading
        self._b = b

    @property
    def b(self) -> 'ServiceB':
        return self._b.get() # Deferred resolution

class ServiceB:
    def __init__(self, a: Inject[ServiceA]) -> None:
        self.a = a

# Register
injector.register(
    ServiceA,
    lambda: ServiceA(Lazy(ServiceB, lambda: injector.resolve(ServiceB))),
)
injector.register(ServiceB, lambda: ServiceB(injector.resolve(ServiceA)))
# Lazy edges are not treated as cycles
```

### 6.4 Multi-Threading - ThreadSafeInjector

```python
import threading
from typing import List, Any

from di_effect_core.runtime.di import di
from di_effect_core.markers.injection import Inject, Param
from di_effect_core.registry.scope import Scope
from di_effect_core.result.core import Result
from di_effect_core.injector.threading import ThreadSafeInjector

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

# Flask/Django scenario
injector = ThreadSafeInjector() # Thread-safe version

# Register (same as Injector); choose an explicit scope for clarity
# Shared singletons must be thread-safe if accessed by multiple threads
injector.register(PostgresDB, lambda: PostgresDB(), scope=Scope.SINGLETON)

# Concurrent calls (sync handler, for example get_user_orders_sync)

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

# ThreadSafeInjector serializes registry mutations and scope writes; concurrent runs are safe.
```

### 6.5 App-Layer Minimization - Enterprise

For minimal application code with strong testability and deterministic behavior:

- Patterns SSOT: guides/usage/03_ENTERPRISE_POSITIONING.md Section 9
- Canonical examples: guides/usage/01_CODE_EXAMPLES.md Section 11

______________________________________________________________________

## 8. FAQ

> **Section Goal**: Answer common questions about the framework.

### Q1: When should I use Effect vs returning Result directly?

**Use Effect**:

- Need compositional orchestration (map, flat_map)
- Need explicit dependency context
- Lazy execution and testable composition

**Return Result directly**:

- Simple logic with low composition needs
- Clear success/failure boundary
- No dependency context injection

### Q2: How does DI handle cycles?

**Detection**: Detected at registration time, raises DependencyCycleError immediately.

**Solutions**:

```python
# Option 1: Lazy[T]
from di_effect_core.runtime.lazy import Lazy
from di_effect_core.markers.injection import Inject

class B:
    pass

class AWithLazy:
    def __init__(self, b: Lazy[Inject[B]]) -> None:
        self._b = b

# Option 2: Refactor to remove the cycle
class SharedService:
    pass

class ANoCycle:
    def __init__(self, shared: Inject[SharedService]) -> None:
        self.shared = shared
```

### Q3: Which injector should I choose?

| Scenario                           | Choose             |
| ---------------------------------- | ------------------ |
| CLI tools, single-threaded scripts | Injector           |
| Flask/Django (WSGI)                | ThreadSafeInjector |
| FastAPI/aiohttp                    | AsyncInjector      |

### Q4: How large is the overhead?

- **DI resolution**: baseline (not compiled), targets in `guides/perf/01_BENCHMARKS.md` (compiled)
- **Compilation cost**: one-time and low (depends on dependency graph size)
- **Effect cost**: in-memory scale (linear to chain length); measure with performance-target micro measurements

**Conclusion**: Compare DI overhead against your real workload and confirm with `guides/perf/01_BENCHMARKS.md`.

### Q5: How do I debug resolution issues?

```python
# 1. Enable tracing via hooks (extension-only)
from di_effect_core.hooks.core import get_global_hooks
from di_effect_observability.plugins.opentelemetry import OpenTelemetryPlugin
from di_effect_core.injector.core import Injector

get_global_hooks().register(OpenTelemetryPlugin())
injector = Injector()

# 2. Inspect dependency graph
mermaid = injector.dependency_graph.to_mermaid()
# graph TD
# UserService --> Database
# UserService --> Cache

# 3. Detailed error info (automatic)
# DependencyNotFoundError:
# Cannot resolve Database
# Path: UserService -> Database
# Suggestion: Did you mean DatabasePool?
```

### Q6: Which Python versions are supported?

- **Supported versions**: Python 3.6-3.13 (via compat modules)
- **compat modules** (`di_effect_compat` + metadata):
- `cache`, `cached_property` -> `di_effect_compat.cache`
- `singledispatchmethod` -> `di_effect_compat.dispatch`
- `asynccontextmanager`, `nullcontext` -> `di_effect_compat.contextlib`
- `importlib.metadata` -> `di_effect_compat.metadata`
- `importlib.resources` -> `di_effect_compat.resources`

**Continued**:

- `zoneinfo` -> `di_effect_compat.zoneinfo`
- `tomllib` -> `di_effect_compat.toml`
- **Notes**:
- `graphlib` uses stdlib import path (older versions depend on graphlib_backport)
- `asyncio.to_thread` uses a local shim (not in compat modules)
- Typing extensions always come from `typing_extensions` (ADR-009)
- **Type checking**: RUN-90 passes 100%

### Q7: How do I migrate existing code?

**Incremental migration**:

```python
# Step 1: Create injector
from typing import Any
from di_effect_core.runtime.di import di
from di_effect_core.injector.core import Injector
from di_effect_core.markers.injection import Inject
from di_effect_core.result.core import Result

class Database:
    def ping(self) -> str:
        return 'ok'

injector = Injector()

# Step 2: Register existing singletons
existing_db_singleton = Database()
injector.register(Database, lambda: existing_db_singleton)

# Step 3: Convert functions gradually
@di.injectable # Add decorator
def my_function(db: Inject[Database]) -> Result[Exception, str]: # Add explicit markers
    # Business logic unchanged
    return Result.success(db.ping())

# Step 4: Replace direct calls with Injector.run
# Old: value = my_function(db)
# New: result = injector.run(my_function); value = result.fold(on_failure, on_success)
```

**Tip**: `unwrap()` raises `UnwrapError` on failure (carries the Result). Use only at boundaries or in tests; prefer `fold` or combinators (`map`/`flat_map`/`or_else`) in business paths.

### Q8: How does it compare with other DI frameworks?

| Feature                 | di_effect_core          | injector | dependency_injector |
| ----------------------- | ----------------------- | -------- | ------------------- |
| Effect system           | Yes (built-in)          | No       | No                  |
| Async support           | Yes (native)            | No       | Partial             |
| Progressive compilation | Yes                     | No       | No                  |
| Cycle detection         | Yes (registration time) | Runtime  | Runtime             |
| Type safety             | Yes (100%)              | Partial  | Partial             |

______________________________________________________________________

## Appendix A: ADR Quick Index

**Core architecture**:

- [ADR-001](../../adr/ADR-001-IMMUTABILITY.md) - Core Data Structure Immutability
- [ADR-002](../../adr/ADR-002-EFFECT_FIVE_LAYER.md) - Five-Layer Effect Architecture
- [ADR-003](../../adr/ADR-003-EFFECT_STANDARDIZATION.md) - Core Effect Type Standardization

**Concurrency model**:

- [ADR-010](../../adr/ADR-010-ASYNC_PROCESSING.md) - Async Injector Architecture
- [ADR-012](../../adr/ADR-012-THREAD_SAFETY.md) - Thread Safety Strategy

**Performance optimization**:

- [ADR-013](../../adr/ADR-013-PROGRESSIVE_COMPILATION.md) - Progressive Execution Plan Compilation
- [ADR-016](../../adr/ADR-016-GLOBAL_CACHE.md) - Cross-Injector Global Cache Strategy

**Dependency integration**:

- [ADR-007](../../adr/ADR-007-EXCEPTIONS_IMPLEMENTATION.md) - Framework Exceptions Taxonomy
- [ADR-008](../../adr/ADR-008-BACKPORTS_INTEGRATION.md) - Backports Integration

______________________________________________________________________

## Appendix B: Glossary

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

- **Copyright**: (c) 2026 di-effect-core Project
- **License**: Apache 2.0
- **Maintenance**: Active Development
