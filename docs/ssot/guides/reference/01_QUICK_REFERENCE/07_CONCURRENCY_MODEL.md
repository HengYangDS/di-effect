# Concurrency Model

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [DI+Effect Framework - Quick Reference](../01_QUICK_REFERENCE.md)

## Single-threaded - default

```python
from di_effect_core.injector.core import Injector

injector = Injector()  # no locks, fastest
```

### Multi-threaded

```python
from di_effect_core.injector.threading import ThreadSafeInjector

injector = ThreadSafeInjector()  # ADR-012: lock-free reads + scope write locks
```

### Async

```python
from typing import Any
from di_effect_core.injector.asyncio import AsyncInjector
from di_effect_core.runtime.di import di
from di_effect_core.markers.injection import Inject
from di_effect_core.result.base import Result
from di_effect_core.registry.scope import Scope


class Databasee:
    pass


class Cache:
    pass


async_injector = AsyncInjector()  # ADR-010
async_injector.register(Databasee, lambda: Databasee(), scope=Scope.SINGLETON)
async_injector.register(Cache, lambda: Cache(), scope=Scope.SINGLETON)


@di.injectable
async def handler(
    db: Inject[Databasee], cache: Inject[Cache]
) -> Result[Exception, str]:
    _ = cache
    return Result.success(f"ready:{db.__class__.__name__}")


async def run_async() -> Any:
    result = await async_injector.run(handler)
    async_message = result.fold(
        lambda error: f"Error: {error}",
        lambda value: f"Value: {value}",
    )
    # db, cache resolved concurrently (asyncio.gather)
    _ = async_message
```
