# Common Pitfalls

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../02_DEVELOPER_CHEATSHEET.md](../02_DEVELOPER_CHEATSHEET.md)

### Incorrect flat_map Return Type

```python
from typing import Callable, Any
from di_effect_core.runtime.effect import Effect


# Incorrect: returns Result instead of Effect
def flat_map_incorrect(effect: Effect, f: Callable) -> Any:
    ctx = {}
    return effect._fn(ctx).map(
        lambda value: f(value)._fn(ctx)
    )  # loses Effect structure


# Correct: returns Effect[R, E, U]
def flat_map_correct(effect: Effect, f: Callable) -> Effect:
    def _chained(ctx: Any) -> Any:
        result = effect._fn(ctx)
        if result.is_success():
            return f(result.value)._fn(ctx)
        return result

    return Effect(_chained)
```

### Forgot to Cache Signatures

```python
from typing import Any
import inspect
from di_effect_compat.cache import cache


# Incorrect: reflect every time (slow)
def analyze_uncached(fn: Any) -> Any:
    return inspect.signature(fn)


# Correct: cached
@cache
def analyze(fn: Any) -> Any:
    return inspect.signature(fn)  # cached (see BENCHMARK_SPEC)
```

### REQUEST Dependency Leakage

```python
import asyncio
from typing import Any
from di_effect_core.injector.asyncio import AsyncInjector
from di_effect_core.registry.scope import Scope


class UserService:
    def __init__(self) -> None:
        self.calls = 0

    async def do_something(self) -> None:
        await asyncio.sleep(0)
        self.calls += 1


# Incorrect: use REQUEST outside scope
async def run_request_flow() -> Any:
    async_injector = AsyncInjector()
    async_injector.register(UserService, lambda: UserService(), scope=Scope.REQUEST)

    async with async_injector.scope(user_id=123):
        service = await async_injector.resolve(UserService)

    # Outside scope (incorrect)
    # await service.do_something() # user_id already invalid

    # Correct: complete work inside scope
    async with async_injector.scope(user_id=123):
        service = await async_injector.resolve(UserService)
        await service.do_something()
```

---
