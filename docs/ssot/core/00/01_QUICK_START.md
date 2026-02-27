# 00.01 - Quick Start Guide

- **Document Series**: 00 Overview (Part 1/2)
- **Next**: [../00/02_EXAMPLES_FAQ.md](../00/02_EXAMPLES_FAQ.md)
- **Reading Time**: 20 minutes
- **Status**: Complete
- **Last Updated**: 2026-02-12
- **Reference map**:
  [../../guides/data-platform/00_INTRO/02_OVERVIEW.md](../../guides/data-platform/00_INTRO/02_OVERVIEW.md)
  (Dao -> Fa -> Shu -> Yong)

---

## Quick Navigation

| Document                                                                                                              | Content                                   | Reading Time |
| --------------------------------------------------------------------------------------------------------------------- | ----------------------------------------- | ------------ |
| **../00/01_QUICK_START.md** (current)                                                                                 | Quick start, core concepts, API reference | 20 minutes   |
| [../00/02_EXAMPLES_FAQ.md](../00/02_EXAMPLES_FAQ.md)                                                                  | Full examples, performance, FAQ           | 20 minutes   |
| [../01/01_LAYERS_DSL.md](../01/01_LAYERS_DSL.md) + [../01/02_CONCURRENCY_GRAPH.md](../01/02_CONCURRENCY_GRAPH.md)     | Full architecture, concurrency model      | 30 minutes   |
| [../02/01_CORE_TYPES_SPEC.md](../02/01_CORE_TYPES_SPEC.md) + [../02/02_ADVANCED_TYPES.md](../02/02_ADVANCED_TYPES.md) | Type system details                       | 25 minutes   |

---

## Table of Contents

0. [Minimal Onboarding Path (Week 1)](#0-minimal-onboarding-path-week-1)
1. [Why This Framework](#1-why-this-framework)
2. [Core Concepts](#2-core-concepts)
3. [Quick Start](#3-quick-start)
4. [ADR Decision Summary](#4-adr-decision-summary)
5. [API Reference](#5-api-reference)

---

## 0. Minimal Onboarding Path (Week 1)

> **Section Goal**: Provide a lowest-friction path that covers roughly 20% of materials and reaches
> 80% day-to-day contribution readiness.

### 0.1 Must Read (in order)

1. [README.md](../../../../README.md) - project map and package entry points
2. [../00/00_STATUS.md](../00/00_STATUS.md) - current implementation status and quality baseline
3. [../01/01_LAYERS_DSL.md](../01/01_LAYERS_DSL.md) - five-layer mental model
4. [../../adr/ADR-002-EFFECT_FIVE_LAYER.md](../../adr/ADR-002-EFFECT_FIVE_LAYER.md) - architecture
   decision anchor
5. [../../guides/reference/04_TESTING_STRATEGY.md](../../guides/reference/04_TESTING_STRATEGY.md) -
   test and verification expectations

### 0.2 Day-1 Command Checklist

```bash
# Environment and dependency baseline
python -m pip install -U pip
python -m pip install -e ".[dev,test]"

# Fast safety checks (changed-only)
python -m scripts.run.run_policy --mode fast --changed-only

# Core smoke tests
python -m pytest tests/unit/di_effect_core -q
```

### 0.3 Exit Criteria (End of Week 1)

- Can explain `Result -> Effect -> Computation -> Dependency -> Injector` in own words.
- Can add one dependency-injected service and pass existing unit tests.
- Can run policy gates locally and interpret first failing check.

---

## 1. Why This Framework

> **Section Goal**: Understand the core problems solved by the DI + Effect framework and the value
> it provides.

### 1.1 Problems Solved

#### Problem 1: Dependency management is messy

```python
# Manual dependency wiring (traditional approach)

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


# Problems:
# - Explosion of code with 10+ dependencies (20-level nesting)
# - Manual singleton management (globals or singleton pattern)
# - Testing is hard (cannot mock intermediate dependencies)
# - Lifecycle confusion (when to close connections?)
```

##### DI framework solution

```python
from di_effect_core.runtime.di import di
from di_effect_core.injector.core import Injector
from di_effect_core.markers.injection import Inject, Param
from di_effect_core.result.core import Result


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

# Automatic dependency resolution
injector = Injector()

# Declare dependencies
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


# Execute (db and cache are resolved automatically)
result = injector.run(create_order, order_data={"item": "laptop"})
if result.is_success():
    order = result.value
else:
    raise result.error
```

Note: `redis_url` may point to any Redis-protocol engine (for example, Dragonfly) when you stay
within core Redis commands.

###### Problem 2: Error handling is cumbersome

```python
# Traditional exception handling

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


# Problems:
# - Nested try/except is hard to maintain
# - Error codes and exceptions are mixed
# - Not type-safe (returns (data, error) tuple)
```

###### Effect framework solution

```python
from typing import Tuple

from di_effect_core.injector.core import Injector
from di_effect_core.markers.injection import Inject, Param
from di_effect_core.result.core import Result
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


# Functional error handling with Result composition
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


# Use
result = injector.run(process_user, user_id=1)

if result.is_success():
    user, orders = result.value
    message = f"Got {len(orders)} orders for {user.name}"  # Dev/debug; use logger.info in production
else:
    message = f"Error: {result.error}"  # Type-safe; use logger.error in production
```

### 1.2 Core Advantages

| Capability                | Traditional              | DI + Effect Framework                                               |
| ------------------------- | ------------------------ | ------------------------------------------------------------------- |
| **Dependency management** | Manual creation, globals | Automatic resolution, lifecycle management                          |
| **Error handling**        | Nested try/except        | Result[E, T] monad                                                  |
| **Testing**               | Hard (global state)      | Isolated (override injection)                                       |
| **Type safety**           | Partial                  | 100% (RUN-90)                                                       |
| **Concurrency**           | Manual locks             | Three-tier model                                                    |
| **Performance**           | N/A                      | Targets in `guides/perf/01_BENCHMARKS.md` (progressive compilation) |
| **Maintainability**       | Low (tight coupling)     | High (loose coupling)                                               |

---

## 2. Core Concepts

### 2.1 Five-Layer Architecture - ADR-002

> **Section Goal**: Understand the five-layer separation of responsibilities and the user-facing
> path.

```mermaid
%%{init: {"theme": "neutral", "flowchart": {"nodeSpacing": 24, "rankSpacing": 28, "padding": 4, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontSize": "12px"}}}%%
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

| Layer   | Component              | Responsibility                              | Notes                               |
| ------- | ---------------------- | ------------------------------------------- | ----------------------------------- |
| Layer 0 | `Result[E, T]`         | Explicit error boundary                     | Variance rules in ADR-009           |
| Layer 1 | `Effect[R, E, T]`      | Pure composition (ctx + Result)             | Compose only, no execution          |
| Layer 2 | `Computation[R, E, T]` | Dependency declaration + extension metadata | Policy wrapper over Effect          |
| Layer 3 | Registry/Scope         | Registry/Scope/Provider                     | Dependency management and lifecycle |
| Layer 4 | `Injector`             | Resolution + execution orchestration        | Concurrency support                 |

```python
from di_effect_core.runtime.effect import Effect
from di_effect_core.injector.core import Injector
from di_effect_core.runtime.di import di
from di_effect_core.markers.injection import Inject
from di_effect_core.result.core import Result


class Database:
    def __init__(self) -> None:
        self.last_saved = None

    def save(self, order: "Order") -> None:
        self.last_saved = order


class Order:
    def __init__(self, order_id: int) -> None:
        self.id = order_id


# Layer 1: pure Effect
effect = Effect.pure(10).map(lambda x: x * 2)
result = effect.run({})  # Result[Exception, int]
effect_message = result.fold(
    lambda error: f"Error: {error}",
    lambda value: f"Value: {value}",
)

# Layers 2-4: DI injection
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

### 2.2 Key ADR Decisions

**ADR-002**: Five-layer architecture

- **Decision**: Decouple pure composition from runtime execution, with clear layers.
- **Reason**: Stable semantics, testable, evolvable.
- **Impact**: Composition layers do not depend on injector or executor.

**ADR-004**: `Injector.run()` returns Result

- **Decision**: `Injector.run() -> Result[E, T]`; framework errors still raise exceptions.
- **Reason**: Business errors are composable; framework errors fail fast.
- **Impact**: No nested Result, no exception swallowing.

**ADR-010 + ADR-012**: Three-tier concurrency model

- **Tier 1**: Injector (single-threaded, default)
- **Tier 2**: ThreadSafeInjector (multi-threaded, lock-free reads, locked Scope writes)
- **Tier 3**: AsyncInjector (async, `asyncio.gather` concurrency)

**ADR-007**: Exception taxonomy

- **Decision**: Framework errors inherit from `di_effect_core.exceptions.Error`.
- **Benefit**: Structured context and consistent observability; business errors stay in Result.

---

## 3. Quick Start

> **Section Goal**: Get up and running with DI + Effect in 5 minutes.

### 3.1 Install

```bash
# The framework is implemented in di-effect-core
# Dependency versions in pyproject.toml are the SSOT
ENV-10

# Optional capabilities (examples)
# ENV-11
```

### 3.2 Hello World - DI

```python
from di_effect_core.injector.core import Injector
from di_effect_core.runtime.di import di
from di_effect_core.markers.injection import Inject, Param
from di_effect_core.registry.scope import Scope
from di_effect_core.result.core import Result

# 1. Create injector
injector = Injector()


# 2. Register dependencies
class Database:
    def query(self, sql: str) -> str:
        return f"Result of {sql}"


injector.register(Database, lambda: Database(), Scope.SINGLETON)


# 3. Declare dependency function
@di.injectable
def get_users(db: Inject[Database], limit: Param[int] = 10) -> Result[Exception, str]:
    return Result.success(db.query(f"SELECT * FROM users LIMIT {limit}"))


# 4. Execute (db is injected automatically)
result = injector.run(get_users, limit=5)
query_result = (
    result.unwrap()
)  # Example output; in production use logger.info('query_result', result=result)
```

### 3.3 Hello World - Effect

```python
from di_effect_core.runtime.effect import Effect

# 1. Create Effect
effect = (
    Effect.pure(10)
    .map(lambda x: x * 2)  # 20
    .map(lambda x: x + 5)  # 25
    .map(lambda x: f"Result: {x}")
)

# 2. Execute (lazy evaluation)
result = effect.run({})
value_or_error = result.fold(lambda error: f"Error: {error}", lambda value: value)
```

### 3.4 DI + Effect Composition

```python
from di_effect_core.injector.core import Injector
from di_effect_core.markers.injection import Inject, Param
from di_effect_core.result.core import Result
from di_effect_core.runtime.di import di

injector = Injector()


# Example service
class UserService:
    def get(self, user_id: int) -> Result[ValueError, dict]:
        if user_id > 0:
            return Result.success({"id": user_id, "name": "Alice"})
        return Result.failure(ValueError("Invalid user_id"))


injector.register(UserService, lambda: UserService())


# Business logic (Result + DI)
@di.injectable
def process_user(
    user_service: Inject[UserService],
    user_id: Param[int],
) -> Result[ValueError, str]:
    result = user_service.get(user_id)

    if result.is_success():
        user = result.value
        return Result.success(f"Hello, {user['name']}")
    else:
        return Result.failure(result.error)


# Execute
result = injector.run(process_user, user_id=1)
success_value = result.value  # Example: success case

result = injector.run(process_user, user_id=-1)
failure_error = result.error  # Example: error case
```

---

## 4. ADR Decision Summary

> **Section Goal**: Quick overview of key architecture decisions.

**About output in examples**: These examples capture output as return values to keep data-only
flows. In production, use structured logging (such as structlog) or return data objects. See
**ADR-011: Observability Strategy**.

### 4.1 Core ADRs - first 11

| ADR     | Decision                       | Key Impact                                                      |
| ------- | ------------------------------ | --------------------------------------------------------------- |
| **001** | Pyrsistent immutability        | DependencyGraph uses pmap/pset                                  |
| **002** | Five-layer Effect architecture | Result/Effect/Computation/Registry/Scope/Injector split         |
| **003** | Effect standardization         | Keep it simple, no Effect expansion in 1.0                      |
| **004** | Injector.run returns Result    | Business errors are explicit; framework errors raise exceptions |
| **005** | Scope abstraction              | SINGLETON/TRANSIENT/REQUEST/SESSION lifecycles                  |
| **006** | Constructor injection          | @di.injectable/@di.register decorators                          |
| **007** | Exception taxonomy             | Framework errors inherit Error base                             |
| **008** | Backports integration          | Python 3.6-3.13 compatibility                                   |
| **009** | Type variable management       | Central TypeVar registry (R, E, T; A/B only theoretical)        |
| **010** | Async processing               | AsyncInjector with `asyncio.gather`                             |
| **011** | Observability strategy         | Return, Do Not Print (return data objects)                      |

### 4.2 Auto-Accepted Items - 6 non-controversial

| Item    | Content                              | Effort  |
| ------- | ------------------------------------ | ------- |
| **B-1** | signature cache (compat.cache.cache) | 0.5 day |
| **B-2** | reflection safety limits             | 0.5 day |
| **B-3** | Lazy[T] breaks cycles                | 3 days  |
| **B-4** | generic constraint (E: bound)        | 0.5 day |
| **B-5** | Lifecycle protocol                   | 2 days  |
| **B-6** | detailed diagnostics                 | 3 days  |

### 4.3 Other Key Decisions - ADR-007 to ADR-033

| ADR     | Decision                     | Notes                                                                    |
| ------- | ---------------------------- | ------------------------------------------------------------------------ |
| **007** | Exception taxonomy           | Framework errors inherit Error base                                      |
| **008** | Backports integration        | Python 3.6-3.13 compatibility                                            |
| **009** | Type variable management     | Central TypeVar registry (R, E, T; A/B only theoretical)                 |
| **010** | Async processing             | AsyncInjector with `asyncio.gather`                                      |
| **011** | Observability strategy       | Return, Do Not Print (return data objects)                               |
| **012** | Thread safety                | ThreadSafeInjector (lock-free reads, locked Scope writes)                |
| **013** | Progressive compilation      | Versioned plan, speedup targets in `guides/perf/01_BENCHMARKS.md`        |
| **014** | Parallel resolution          | Not in 1.0 (use AsyncInjector)                                           |
| **015** | OpenTelemetry                | Pluggy hooks support (extension-only)                                    |
| **016** | Global cache                 | Optional GlobalCache overlay (process-local; HybridCache extension-only) |
| **017** | HKT simulation               | Not in 1.0 (ecosystem not mature)                                        |
| **018** | Graph export + visualization | Mermaid + JSON formats + stats output                                    |
| **020** | Enterprise architecture      | Multi-repo strategy plan                                                 |
| **021** | Config adapter               | Typed config via dynaconf/python-dotenv; no custom parser                |
| **022** | Operator laws                | Result/Effect operator laws + law checks                                 |
| **023** | Result definition            | Success/Failure algebra; explicit error channel                          |
| **024** | Result extensions            | Non-core combinators live in extensions                                  |
| **025** | Optional dependencies        | Lazy imports; adapter rules; no core bloat                               |
| **026** | Serialization                | Safe JSON encoding with size/recursion bounds                            |
| **027** | Hook taxonomy                | Hook names + payload contracts (core emits)                              |
| **028** | Error channel strategy       | Business errors in Result; framework errors as exceptions                |
| **029** | MapBackend strategy          | Compat-owned backends; core uses stable map API                          |
| **030** | DepKey policy                | TypeKey/NameKey + alias rules (deterministic identity)                   |
| **031** | Field capability absorption  | No facade; absorb capabilities into core contracts                       |
| **032** | Compat boundary              | `di-effect-compat` is public; no core re-exports                         |
| **033** | Cycle policy                 | Deterministic cycle handling + Lazy[T] rules                             |

### 4.4 Extension Boundary ADRs - Accepted

| ADR     | Decision                       | Notes                                                              |
| ------- | ------------------------------ | ------------------------------------------------------------------ |
| **034** | Pipeline DSL specification     | Extension-only PipelineSpec/StepSpec + metadata schema             |
| **035** | Orchestration adapter contract | Deterministic export ordering + parity tests; adapter policy rules |

---

## 5. API Reference

> **Section Goal**: Understand the core APIs and type signatures.

### 5.0 Decorator Terminology

> **Important**: The framework provides three decorators for different purposes.

| Decorator        | Purpose                     | Target       | ADR     |
| ---------------- | --------------------------- | ------------ | ------- |
| `@di.injectable` | Declare dependency function | **Function** | ADR-006 |
| `@di.pure`       | Wrap pure computation       | **Function** | ADR-006 |
| `@di.register`   | Register dependency class   | **Class**    | ADR-006 |

```python
# @di.injectable - decorate a function to declare dependencies
from di_effect_core.runtime.di import di
from di_effect_core.injector.core import Injector
from di_effect_core.markers.injection import Inject, Param
from di_effect_core.registry.scope import Scope
from di_effect_core.result.core import Result

di = di.use(Injector())


class Database:
    def query(self, sql: str) -> list:
        return []


@di.injectable
def get_users(db: Inject[Database], limit: Param[int] = 10) -> Result[Exception, list]:
    """Explicit dependency markers on parameters declare dependencies."""
    return Result.success(db.query(f"SELECT * FROM users LIMIT {limit}"))


# @di.register - decorate a class to register with injector
@di.register(scope=Scope.SINGLETON)
class UserRepository:
    """Explicit dependency markers on __init__ parameters declare dependencies."""

    def __init__(self, db: Inject[Database]) -> None:
        self.db = db
```

### 5.1 Injector API

```python
from typing import Callable, Type

from di_effect_core.computation.core import Computation
from di_effect_core.registry.scope import Scope
from di_effect_core.result.core import Result
from di_effect_core.types import R, E, T


class DIConfig:
    pass


class Injector:
    """DI injector (single-threaded)."""

    def __init__(self, config: DIConfig = None) -> None:
        """Create injector."""

    def register(
        self,
        dep_type: Type[T],
        factory: Callable[[], T],
        scope: Scope = Scope.SINGLETON,
        override: bool = False,
    ) -> None:
        """Register a dependency (programmatic API).

        Args:
        dep_type: Dependency type (lookup key).
        factory: Factory function.
        scope: Lifecycle strategy.
        override: Whether to override an existing registration.
        """

    def resolve(self, dep_type: Type[T]) -> T:
        """Resolve a single dependency."""

    def run(self, computation: Computation[R, E, T], **overrides) -> Result[E, T]:
        """Execute a computation.

        Args:
        computation: The computation to run.
        **overrides: Temporary dependency overrides.

        Returns:
        Result[E, T]: Business result (success or failure).

        Raises:
        Error: Framework error (missing dependency, cycles, etc.).
        """

        # Decorator APIs are defined in the di.* DSL (ADR-006).
```

### 5.2 Effect API

```python
from typing import Callable, Generic, TypeVar

from di_effect_compat.attrs import frozen
from di_effect_core.types import R, E, T
from di_effect_core.result.core import Result

U = TypeVar("U")


@frozen
class Effect(Generic[R, E, T]):
    """Pure composition (ctx + Result). Variance rules in ADR-009."""

    _thunk: Callable[[R], Result[E, T]]

    @classmethod
    def pure(cls, value: T) -> "Effect[R, E, T]":
        """Lift a value into Effect."""
        return cls(lambda _: Result.success(value))

    def map(self, f: Callable[[T], U]) -> "Effect[R, E, U]":
        """Functor map (U is a local type variable)."""
        return Effect(lambda ctx: self._thunk(ctx).map(f))

    def flat_map(self, f: Callable[[T], "Effect[R, E, U]"]) -> "Effect[R, E, U]":
        """Monad flat_map (preserve Effect structure)."""

        def _next(ctx: R) -> Result[E, U]:
            return self._thunk(ctx).flat_map(lambda value: f(value)._thunk(ctx))

        return Effect(_next)

    def run(self, ctx: R) -> Result[E, T]:
        """Execute the computation."""
        return self._thunk(ctx)
```

### 5.3 Result API

```python
from typing import Callable, Generic, TypeVar

from di_effect_compat.attrs import frozen
from di_effect_core.types import E, T

F = TypeVar("F", bound=Exception)
U = TypeVar("U")


class Result(Generic[E, T]):
    def map(self, f: Callable[[T], U]) -> "Result[E, U]":
        if isinstance(self, Success):
            return Success(f(self.value))
        return self

    def flat_map(self, f: Callable[[T], "Result[E, U]"]) -> "Result[E, U]":
        if isinstance(self, Success):
            return f(self.value)
        return self

    def map_error(self, f: Callable[[E], F]) -> "Result[F, T]":
        if isinstance(self, Failure):
            return Failure(f(self.error))
        return self

    def or_else(self, f: Callable[[E], "Result[F, T]"]) -> "Result[F, T]":
        if isinstance(self, Failure):
            return f(self.error)
        return self

    def fold(self, on_failure: Callable[[E], U], on_success: Callable[[T], U]) -> U:
        if isinstance(self, Success):
            return on_success(self.value)
        return on_failure(self.error)

    def unwrap(self) -> T:
        if isinstance(self, Success):
            return self.value
        raise self.error


@frozen(slots=True)
class Success(Result[E, T]):
    """Success result."""

    value: T


@frozen(slots=True)
class Failure(Result[E, T]):
    """Failure result."""

    error: E
```

### 5.4 Scope Enum

```python
from enum import Enum


class Scope(Enum):
    SINGLETON = "singleton"  # One instance per process
    TRANSIENT = "transient"  # New instance each time
    REQUEST = "request"  # One instance per request/task
    SESSION = "session"  # One instance per session/tenant
```

---

## Next Steps

Read [../00/02_EXAMPLES_FAQ.md](../00/02_EXAMPLES_FAQ.md) for:

- FastAPI integration examples
- Testing best practices
- Multi-threaded and async usage
- App-layer minimization patterns (guides/usage/03_ENTERPRISE_POSITIONING.md Section 9)
- Performance checks
- FAQ
