# Core Concepts

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../01_QUICK_REFERENCE.md](../01_QUICK_REFERENCE.md)

### 1. Five-Layer Effect Architecture

```python
from di_effect_core.runtime.effect import Effect
from di_effect_core.injector.core import Injector
from di_effect_core.keys.core import TypeKey
from di_effect_core.registry.registry import Registry
from di_effect_core.registry.scope import Scope
from di_effect_core.result.base import Result
from di_effect_core.scope.manager import ScopeManager
from di_effect_core.runtime.di import di
from di_effect_core.markers.injection import Inject, Param


class Databasee:
    def get_user(self, user_id: int) -> "User":
        return User(user_id)


class User:
    def __init__(self, user_id: int) -> None:
        self.id = user_id


# Layer 0: Result[E, T]
result = Result.success(42)

# Layer 1: Effect[R, E, T] - pure composition
effect = Effect.pure(42).map(lambda x: x * 2)
effect_result = effect.run({})  # Result[Exception, int]
effect_message = effect_result.fold(
    lambda error: f"Error: {error}",
    lambda value: f"Value: {value}",
)


# Layer 2: Computation[R, E, T] - policy wrapper over Effect + metadata/hooks
@di.injectable
def handler(db: Inject[Databasee], user_id: Param[int]) -> Result[Exception, User]:
    return Result.success(db.get_user(user_id))


# Layer 3: Dependency management (Registry/Scope) - inside Injector
registry = Registry()
db_key = TypeKey(Databasee)
registry.register(db_key, lambda: Databasee(), scope=Scope.SINGLETON)
reg = registry.get(db_key)
if reg is None:
    raise RuntimeError("Registration missing")
scope = ScopeManager(registry.get_global_version())
db = scope.get_instance(db_key, reg)

# Layer 4: Injector - orchestration
injector = Injector()
result = injector.run(handler, user_id=123)
user_message = result.fold(
    lambda error: f"Error: {error}",
    lambda user: f"User: {user}",
)
```

**Note**: For pure functions that return a plain value, use `di.pure` or `Computation.from_pure` to
wrap into a Result.

### 2. Result Monad

```python
# Type-safe error handling
from di_effect_core.result.base import Result


def parse_int(s: str) -> Result[ValueError, int]:
    try:
        return Result.success(int(s))
    except ValueError as exc:
        return Result.failure(exc)


result = Result.success("42").flat_map(parse_int)
# Success(value=42)

result = Result.success("bad").flat_map(parse_int)
# Failure(error=ValueError('Not a number'))
```

- **Result core combinators**: map/flat_map/map_error/or_else/fold + sequence/traverse (fail-fast).
- **Result extensions**: `di_effect_core.result.combinators` (map_or/map_or_else, apply,
  zip/zip_with, swap (only when Success holds Exception), ensure) +
  `di_effect_core.result.inspectors` (inspect_success/inspect_failure).

### Result vs Exception Boundaries

| Boundary                 | Use Result                                                 | Use Exceptions                                                    | Notes                                 |
| ------------------------ | ---------------------------------------------------------- | ----------------------------------------------------------------- | ------------------------------------- |
| Business/domain failures | expected validation errors, missing data, policy decisions | -                                                                 | Result carries business failures      |
| Platform/system failures | -                                                          | infra outages, adapter bugs, misconfiguration, programming errors | Exceptions bubble to failure boundary |
| Boundary crossing        | Result -> exception only at adapter boundaries             | Exception -> Failure only when explicitly captured                | Keep classification stable            |

### 3. Dependency Injection

```python
from typing import Any
from di_effect_core.injector.core import Injector
from di_effect_core.markers.injection import Inject, Param
from di_effect_core.result.base import Result
from di_effect_core.registry.scope import Scope
from di_effect_core.runtime.di import di


class Databasee:
    def __init__(self, dsn: str) -> None:
        self.dsn = dsn

    def save(self, order: "Order") -> None:
        _ = order
        return None


class Cache:
    def invalidate(self, key: str) -> None:
        _ = key
        return None


class Order:
    def __init__(self, order_id: int) -> None:
        self.id = order_id


injector = Injector()

# Register
injector.register(Databasee, lambda: Databasee("conn"), Scope.SINGLETON)
injector.register(Cache, lambda: Cache(), Scope.TRANSIENT)

# Resolve
db = injector.resolve(Databasee)


# Auto-inject
@di.injectable
def create_order(
    db: Inject[Databasee],
    cache: Inject[Cache],
    data: Param[dict],
) -> Result[Exception, Order]:
    order = Order(**data)
    db.save(order)
    cache.invalidate(f"order:{order.id}")
    return Result.success(order)


result = injector.run(create_order, data={"order_id": 1})
order_message = result.fold(
    lambda error: f"Error: {error}",
    lambda order: f"Order: {order}",
)
```

**Note**: Bare Python types are shorthand for `TypeKey`. Use `NameKey` for named/config
dependencies; no implicit type/name conversion. **Note**: `@di.register` uses a bound facade; bind
first with `di = di.use(Injector())`.

---
