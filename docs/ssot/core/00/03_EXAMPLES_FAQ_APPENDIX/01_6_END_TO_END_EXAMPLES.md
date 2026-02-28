# 6. End-to-End Examples

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../03_EXAMPLES_FAQ_APPENDIX.md](../03_EXAMPLES_FAQ_APPENDIX.md)

> **Section Goal**: Understand usage in web apps, testing, and multi-threading through concrete
> examples.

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

### 6.2 Testing - Override Injection

```python
from typing import Any
import pytest
from unittest.mock import AsyncMock
from di_effect_core.injector.asyncio import AsyncInjector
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
    # 1. Create test injector
    test_di = AsyncInjector()

    # 2. Mock dependencies
    mock_db = AsyncMock(spec=Database)
    mock_db.query.return_value = [{"id": 1, "item": "laptop"}]

    mock_cache = AsyncMock(spec=Cache)
    mock_cache.get.return_value = None

    test_di.register(Database, lambda: mock_db)
    test_di.register(Cache, lambda: mock_cache)

    # 3. Run test
    result = await test_di.run(get_user_orders, user_id=1)

    # 4. Assertions
    assert result.is_success()
    assert result.value == [{"id": 1, "item": "laptop"}]

    # Verify calls
    mock_cache.get.assert_called_once_with("orders:1")
    mock_db.query.assert_called_once_with(1)
    mock_cache.set.assert_called_once_with("orders:1", [{"id": 1, "item": "laptop"}])
```

### 6.3 Circular Dependency Handling - Lazy[T]

```python
from di_effect_core.injector.core import Injector
from di_effect_core.runtime.lazy import Lazy
from di_effect_core.markers.injection import Inject

injector = Injector()


# Problem: A -> B, B -> A (cycle)
class ServiceA0:
    def __init__(self, b: "ServiceB0") -> None:
        self.b = b


class ServiceB0:
    def __init__(self, a: ServiceA0) -> None:
        self.a = a


# Direct registration raises DependencyCycleError
# injector.register(ServiceA0, lambda: ServiceA0(injector.resolve(ServiceB0)))
# injector.register(ServiceB0, lambda: ServiceB0(injector.resolve(ServiceA0)))


# Use Lazy[T] to break the cycle
class ServiceA:
    def __init__(self, b: Lazy[Inject["ServiceB"]]) -> None:  # Lazy loading
        self._b = b

    @property
    def b(self) -> "ServiceB":
        return self._b.get()  # Deferred resolution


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
from di_effect_core.result.base import Result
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
injector = ThreadSafeInjector()  # Thread-safe version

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

---
