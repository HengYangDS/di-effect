# Performance Tuning

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../02_DEVELOPER_CHEATSHEET.md](../02_DEVELOPER_CHEATSHEET.md)

### Use Caches

```python
# ADR-008: backports
from typing import Any
import inspect
from di_effect_compat.cache import cache, cached_property


@cache  # target: see BENCHMARK_SPEC
def expensive_analysis(fn: Any) -> Any:
    return inspect.signature(fn)


def analyze(fn: Any) -> Any:
    return expensive_analysis(fn)


class Computation:
    @cached_property  # lazy
    def dep(self) -> Any:
        return analyze(self._fn)
```

### Progressive Compilation

```python
from typing import Any
from di_effect_core.injector.core import Injector

# ADR-013: progressive compilation targets (see BENCHMARK_SPEC)
injector = Injector(auto_compile=True)


def handler() -> Any:
    return 1


# Call 1-2: interpreted (cold)
injector.run(handler).fold(lambda error: None, lambda value: None)

# Call 3+: compiled (warm)
injector.run(handler).fold(lambda error: None, lambda value: None)
```

### Async Concurrency

```python
from typing import Any
from di_effect_core.injector.asyncio import AsyncInjector
from di_effect_core.runtime.di import di
from di_effect_core.markers.injection import Inject
from di_effect_core.registry.scope import Scope
from di_effect_core.result.base import Result


class Databasee:
    pass


class Cache:
    pass


# ADR-010: asyncio.gather for concurrent resolution
async_injector = AsyncInjector()
async_injector.register(Databasee, lambda: Databasee(), scope=Scope.SINGLETON)
async_injector.register(Cache, lambda: Cache(), scope=Scope.SINGLETON)


@di.injectable
async def handler(
    db: Inject[Databasee], cache: Inject[Cache]
) -> Result[Exception, str]:
    _ = cache
    return Result.success(f"ready:{db.__class__.__name__}")


async def run_request() -> Any:
    # db and cache resolved concurrently
    result = await async_injector.run(handler)
    result.fold(lambda error: None, lambda value: None)
```

---
