# Framework Overview - Foundations and Concepts

- **Status**: Active
- **Last Updated**: 2026-03-27
- **Reference map**: [Framework Overview](framework-overview.md)
- **Back**: [Framework Overview](framework-overview.md)

Onboarding path, problem framing, and core architecture concepts extracted from the overview entrypoint.

## Contents

- [Minimal Onboarding Path (Week 1)](#minimal-onboarding-path-week-1)
- [Why This Framework](#why-this-framework)
- [Core Concepts](#core-concepts)

______________________________________________________________________

## Minimal Onboarding Path (Week 1)

> **Section Goal**: Provide a lowest-friction path that covers roughly 20% of materials and reaches
> 80% day-to-day contribution readiness.

### Must Read (in order)

1. [DI+Effect Framework - SSOT Design Documentation](../README.md) - project map and package
   entry points
1. [DI + Effect Framework - Project Status Report](framework-overview.md) - current implementation
   status and quality baseline
1. [Architecture Layers and DSL](architecture-layers.md) - five-layer mental model
1. [ADR-002](../adr/accepted/adr-002-effect-five-layer.md) - architecture decision anchor
1. [Testing Strategy](../guides/reference/testing-strategy.md)
   \- test and verification expectations

#### Day-1 Command Checklist

```bash
## Environment and dependency baseline
python -m pip install -U pip
python -m pip install -e ".[dev,test]"

## Fast safety checks (changed-only)
python -m scripts.run.run_policy --mode fast --changed-only

## Core smoke tests
python -m pytest tests/unit/di_effect_core -q
```

#### Exit Criteria (End of Week 1)

- Can explain `Result -> Effect -> Computation -> Dependency -> Injector` in own words.
- Can add one dependency-injected service and pass existing unit tests.
- Can run policy gates locally and interpret first failing check.

______________________________________________________________________

## Why This Framework

> **Section Goal**: Understand the core problems solved by the DI + Effect framework and the value
> it provides.

### Problems Solved

#### Problem 1: Dependency management is messy

```python
## Manual dependency wiring (traditional approach)

import sys
from typing import Any


class Config:
    db_url = "postgres://"
    redis_url = "redis://"


def load_config() -> Config:
    return Config()


class PostgresDB:
    def __init__(self, url: str) -> None:
        self.url = url


class RedisCache:
    def __init__(self, url: str) -> None:
        self.url = url


class OrderRepository:
    def __init__(self, db: PostgresDB) -> None:
        self.db = db


class OrderService:
    def __init__(self, repo: OrderRepository, cache: RedisCache) -> None:
        self.repo = repo
        self.cache = cache


class OrderHandler:
    def __init__(self, service: OrderService) -> None:
        self.service = service


def create_order_handler() -> Any:
    config = load_config()
    db = PostgresDB(config.db_url)
    cache = RedisCache(config.redis_url)
    repo = OrderRepository(db)
    service = OrderService(repo, cache)
    return OrderHandler(service)


## Problems:
## - Explosion of code with 10+ dependencies (20-level nesting)
## - Manual singleton management (globals or singleton pattern)
## - Testing is hard (cannot mock intermediate dependencies)
## - Lifecycle confusion (when to close connections?)
```

##### DI framework solution

```python
from di_effect_core.runtime.di import di
from di_effect_core.injector.core import Injector
from di_effect_core.markers.injection import Inject, Param
from di_effect_core.result.base import Result


class Config:
    db_url = "postgres://"
    redis_url = "redis://"


def load_config() -> Config:
    return Config()


class Database:
    def save(self, order: "Order") -> None:
        raise NotImplementedError("Implement in a concrete database")


class Cache:
    def invalidate(self, key: str) -> None:
        raise NotImplementedError("Implement in a concrete cache")


class PostgresDB(Database):
    def __init__(self, url: str) -> None:
        self.url = url
        self.saved = []

    def save(self, order: "Order") -> None:
        self.saved.append(order)


class RedisCache(Cache):
    def __init__(self, url: str) -> None:
        self.url = url
        self.invalidated = []

    def invalidate(self, key: str) -> None:
        self.invalidated.append(key)


class Order:
    def __init__(self, **data: object) -> None:
        self.id = data.get("id", 0)


config = load_config()

## Automatic dependency resolution
injector = Injector()

## Declare dependencies
injector.register(Database, lambda: PostgresDB(config.db_url))
injector.register(Cache, lambda: RedisCache(config.redis_url))


@di.injectable
def create_order(
    db: Inject[Database],
    cache: Inject[Cache],
    order_data: Param[dict],
) -> Result[Exception, Order]:
    # Dependencies are injected; focus on business logic
    order = Order(**order_data)
    db.save(order)
    cache.invalidate(f"order:{order.id}")
    return Result.success(order)


## Execute (db and cache are resolved automatically)
result = injector.run(create_order, order_data={"item": "laptop"})
if result.is_success():
    order = result.value
else:
    raise result.error
```

Note: `redis_url` may point to any Redis-protocol engine (for example, Dragonfly) when you stay
within core Redis commands.

#### Problem 2: Error handling is cumbersome

```python
## Traditional exception handling

from typing import Any


class NetworkError(Exception):
    pass


class DatabaseError(Exception):
    pass


class User:
    def __init__(self, user_id: Any) -> None:
        self.id = user_id


class DB:
    def get_user(self, user_id: Any) -> Any:
        if user_id is None:
            return None
        return User(user_id)


class API:
    def fetch_orders(self, user_id: Any) -> Any:
        return []


class Logger:
    def error(self, message: str) -> Any:
        sys.stderr.write(message + "\n")


db = DB()
api = API()
logger = Logger()


def process_user(user_id: Any) -> Any:
    try:
        user = db.get_user(user_id)
        if not user:
            return None, "User not found"

        try:
            orders = api.fetch_orders(user.id)
        except NetworkError as e:
            logger.error(f"API failed: {e}")
            return None, "API error"

        return (user, orders), None
    except DatabaseError as e:
        logger.error(f"DB failed: {e}")
        return None, "Database error"


## Problems:
## - Nested try/except is hard to maintain
## - Error codes and exceptions are mixed
## - Not type-safe (returns (data, error) tuple)
```

##### Effect framework solution

```python
from typing import Tuple

from di_effect_core.injector.core import Injector
from di_effect_core.markers.injection import Inject, Param
from di_effect_core.result.base import Result
from di_effect_core.runtime.di import di


class User:
    def __init__(self, user_id: int) -> None:
        self.id = user_id
        self.name = f"user-{user_id}"


class Orders(list):
    pass


class Database:
    def get_user(self, user_id: int) -> Result[Exception, User]:
        return Result.success(User(user_id))


class API:
    def fetch_orders(self, user_id: int) -> Result[Exception, Orders]:
        return Result.success(Orders())


## Functional error handling with Result composition
injector = Injector()


@di.injectable
def process_user(
    user_id: Param[int],
    db: Inject[Database],
    api: Inject[API],
) -> Result[Exception, Tuple[User, Orders]]:
    return (
        Result.success(user_id)
        .flat_map(db.get_user)  # Result[Exception, User]
        .flat_map(
            lambda user: api.fetch_orders(user.id).map(lambda orders: (user, orders))
        )  # Result[Exception, Tuple]
    )


## Use
result = injector.run(process_user, user_id=1)

if result.is_success():
    user, orders = result.value
    message = f"Got {len(orders)} orders for {user.name}"  # Dev/debug; use logger.info in production
else:
    message = f"Error: {result.error}"  # Type-safe; use logger.error in production
```

#### Core Advantages

| Capability                | Traditional              | DI + Effect Framework                                                                |
| ------------------------- | ------------------------ | ------------------------------------------------------------------------------------ |
| **Dependency management** | Manual creation, globals | Automatic resolution, lifecycle management                                           |
| **Error handling**        | Nested try/except        | Result[E, T] monad                                                                   |
| **Testing**               | Hard (global state)      | Isolated (override injection)                                                        |
| **Type safety**           | Partial                  | 100% ([RUN-90](../guides/reference/runbook-registry.md))                             |
| **Concurrency**           | Manual locks             | Three-tier model                                                                     |
| **Performance**           | N/A                      | Targets in [Benchmark Guide](../guides/perf/benchmarks.md) (progressive compilation) |
| **Maintainability**       | Low (tight coupling)     | High (loose coupling)                                                                |

______________________________________________________________________

## Core Concepts

### Five-Layer Architecture - [ADR-002](../adr/accepted/adr-002-effect-five-layer.md)

> **Section Goal**: Understand the five-layer separation of responsibilities and the user-facing
> path.

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 L0["Layer 0 Result"]
 L1["Layer 1 Effect"]
 L2["Layer 2 Comp"]
 L3["Layer 3 Reg/Scope"]
 L4["Layer 4 Injector"]
 L0 --> L1 --> L2 --> L3 --> L4
 classDef layer0 fill:#f8fafc,stroke:#94a3b8,stroke-width:2px,color:#0f172a
 classDef layer1 fill:#fafafa,stroke:#424242,stroke-width:2px,color:#212121
 classDef layer2 fill:#f5f5f5,stroke:#616161,stroke-width:2px,color:#212121
 classDef layer3 fill:#eeeeee,stroke:#757575,stroke-width:2px,color:#212121
 class L0 layer0
 class L1 layer1
 class L2 layer2
 class L3 layer2
 class L4 layer3
```

**Explanation**: The five layers cleanly separate responsibilities. Layer 0 defines the
error/success boundary, Layer 1 provides pure composition semantics, Layer 2 is a policy wrapper
over Effect carrying dependencies and extension metadata, Layer 3 handles dependency management, and
Layer 4 orchestrates runtime resolution and execution.

| Layer   | Component              | Responsibility                              | Notes                                                                            |
| ------- | ---------------------- | ------------------------------------------- | -------------------------------------------------------------------------------- |
| Layer 0 | `Result[E, T]`         | Explicit error boundary                     | Variance rules in [ADR-009](../adr/accepted/adr-009-type-variable-management.md) |
| Layer 1 | `Effect[R, E, T]`      | Pure composition (ctx + Result)             | Compose only, no execution                                                       |
| Layer 2 | `Computation[R, E, T]` | Dependency declaration + extension metadata | Policy wrapper over Effect                                                       |
| Layer 3 | Registry/Scope         | Registry/Scope/Provider                     | Dependency management and lifecycle                                              |
| Layer 4 | `Injector`             | Resolution + execution orchestration        | Concurrency support                                                              |

```python
from di_effect_core.runtime.effect import Effect
from di_effect_core.injector.core import Injector
from di_effect_core.runtime.di import di
from di_effect_core.markers.injection import Inject
from di_effect_core.result.base import Result


class Database:
    def __init__(self) -> None:
        self.last_saved = None

    def save(self, order: "Order") -> None:
        self.last_saved = order


class Order:
    def __init__(self, order_id: int) -> None:
        self.id = order_id


## Layer 1: pure Effect
effect = Effect.pure(10).map(lambda x: x * 2)
result = effect.run({})  # Result[Exception, int]
effect_message = result.fold(
    lambda error: f"Error: {error}",
    lambda value: f"Value: {value}",
)

## Layers 2-4: DI injection
injector = Injector()


@di.injectable
def handler(db: Inject[Database]) -> Result[Exception, str]:
    order = Order(order_id=1)
    db.save(order)
    return Result.success(f"Saved order {order.id}")


result = injector.run(handler)  # Resolve db automatically and execute
handler_message = result.fold(
    lambda error: f"Error: {error}",
    lambda value: f"Value: {value}",
)
```

**Note**: `unwrap()` raises `UnwrapError` on Failure (carrying the interrupted Result). Use it only
at boundaries or in tests. Business flows should prefer `fold` or combinators
(`map`/`flat_map`/`or_else`).

#### Key ADR Decisions

**[ADR-002](../adr/accepted/adr-002-effect-five-layer.md)**: Five-layer architecture

- **Decision**: Decouple pure composition from runtime execution, with clear layers.
- **Reason**: Stable semantics, testable, evolvable.
- **Impact**: Composition layers do not depend on injector or executor.

**[ADR-004](../adr/accepted/adr-004-di-run-return.md)**: `Injector.run()` returns Result

- **Decision**: `Injector.run() -> Result[E, T]`; framework errors still raise exceptions.
- **Reason**: Business errors are composable; framework errors fail fast.
- **Impact**: No nested Result, no exception swallowing.

**[ADR-010](../adr/accepted/adr-010-async-processing.md) + [ADR-012](../adr/accepted/adr-012-thread-safety.md)**: Three-tier concurrency model

- **Tier 1**: Injector (single-threaded, default)
- **Tier 2**: ThreadSafeInjector (multi-threaded, lock-free reads, locked Scope writes)
- **Tier 3**: AsyncInjector (async, `asyncio.gather` concurrency)

**[ADR-007](../adr/accepted/adr-007-exceptions-implementation.md)**: Exception taxonomy

- **Decision**: Framework errors inherit from `di_effect_core.exceptions.Error`.
- **Benefit**: Structured context and consistent observability; business errors stay in Result.
