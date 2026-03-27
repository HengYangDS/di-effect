# Framework Overview - Quick Start and API Reference

- **Status**: Active
- **Last Updated**: 2026-03-27
- **Reference map**: [Framework Overview](framework-overview.md)
- **Back**: [Framework Overview](framework-overview.md)

Quick-start code paths, ADR summary, and API reference extracted from the overview entrypoint.

## Contents

- [Quick Start](#quick-start)
- [ADR Decision Summary](#adr-decision-summary)
- [API Reference](#api-reference)

---

## Quick Start

> **Section Goal**: Get up and running with DI + Effect in 5 minutes.

### Install

```bash
## The framework is implemented in di-effect-core
## Dependency versions in pyproject.toml are the SSOT
ENV-10

## Optional capabilities (examples)
## ENV-11
```

#### Hello World - DI

```python
from di_effect_core.injector.core import Injector
from di_effect_core.runtime.di import di
from di_effect_core.markers.injection import Inject, Param
from di_effect_core.registry.scope import Scope
from di_effect_core.result.base import Result

## Create injector
injector = Injector()


## Register dependencies
class Database:
    def query(self, sql: str) -> str:
        return f"Result of {sql}"


injector.register(Database, lambda: Database(), Scope.SINGLETON)


## Declare dependency function
@di.injectable
def get_users(db: Inject[Database], limit: Param[int] = 10) -> Result[Exception, str]:
    return Result.success(db.query(f"SELECT * FROM users LIMIT {limit}"))


## Execute (db is injected automatically)
result = injector.run(get_users, limit=5)
query_result = (
    result.unwrap()
)  # Example output; in production use logger.info('query_result', result=result)
```

#### Hello World - Effect

```python
from di_effect_core.runtime.effect import Effect

## Create Effect
effect = (
    Effect.pure(10)
    .map(lambda x: x * 2)  # 20
    .map(lambda x: x + 5)  # 25
    .map(lambda x: f"Result: {x}")
)

## Execute (lazy evaluation)
result = effect.run({})
value_or_error = result.fold(lambda error: f"Error: {error}", lambda value: value)
```

#### DI + Effect Composition

```python
from di_effect_core.injector.core import Injector
from di_effect_core.markers.injection import Inject, Param
from di_effect_core.result.base import Result
from di_effect_core.runtime.di import di

injector = Injector()


## Example service
class UserService:
    def get(self, user_id: int) -> Result[ValueError, dict]:
        if user_id > 0:
            return Result.success({"id": user_id, "name": "Alice"})
        return Result.failure(ValueError("Invalid user_id"))


injector.register(UserService, lambda: UserService())


## Business logic (Result + DI)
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


## Execute
result = injector.run(process_user, user_id=1)
success_value = result.value  # Example: success case

result = injector.run(process_user, user_id=-1)
failure_error = result.error  # Example: error case
```

---

## ADR Decision Summary

> **Section Goal**: Quick overview of key architecture decisions.

**About output in examples**: These examples capture output as return values to keep data-only
flows. In production, use structured logging (such as structlog) or return data objects. See
**ADR-011: Observability Strategy**.

### Core ADRs - first 11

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

### Auto-Accepted Items - 6 non-controversial

| Item    | Content                              | Effort  |
| ------- | ------------------------------------ | ------- |
| **B-1** | signature cache (compat.cache.cache) | 0.5 day |
| **B-2** | reflection safety limits             | 0.5 day |
| **B-3** | Lazy[T] breaks cycles                | 3 days  |
| **B-4** | generic constraint (E: bound)        | 0.5 day |
| **B-5** | Lifecycle protocol                   | 2 days  |
| **B-6** | detailed diagnostics                 | 3 days  |

### Other Key Decisions - ADR-007 to ADR-033

| ADR     | Decision                     | Notes                                                                              |
| ------- | ---------------------------- | ---------------------------------------------------------------------------------- |
| **007** | Exception taxonomy           | Framework errors inherit Error base                                                |
| **008** | Backports integration        | Python 3.6-3.13 compatibility                                                      |
| **009** | Type variable management     | Central TypeVar registry (R, E, T; A/B only theoretical)                           |
| **010** | Async processing             | AsyncInjector with `asyncio.gather`                                                |
| **011** | Observability strategy       | Return, Do Not Print (return data objects)                                         |
| **012** | Thread safety                | ThreadSafeInjector (lock-free reads, locked Scope writes)                          |
| **013** | Progressive compilation      | Versioned plan, speedup targets in [Benchmark Guide](../guides/perf/benchmarks.md) |
| **014** | Parallel resolution          | Not in 1.0 (use AsyncInjector)                                                     |
| **015** | OpenTelemetry                | Pluggy hooks support (extension-only)                                              |
| **016** | Global cache                 | Optional GlobalCache overlay (process-local; HybridCache extension-only)           |
| **017** | HKT simulation               | Not in 1.0 (ecosystem not mature)                                                  |
| **018** | Graph export + visualization | Mermaid + JSON formats + stats output                                              |
| **020** | Enterprise architecture      | Multi-repo strategy plan                                                           |
| **021** | Config adapter               | Typed config via dynaconf/python-dotenv; no custom parser                          |
| **022** | Operator laws                | Result/Effect operator laws + law checks                                           |
| **023** | Result definition            | Success/Failure algebra; explicit error channel                                    |
| **024** | Result extensions            | Non-core combinators live in extensions                                            |
| **025** | Optional dependencies        | Lazy imports; adapter rules; no core bloat                                         |
| **026** | Serialization                | Safe JSON encoding with size/recursion bounds                                      |
| **027** | Hook taxonomy                | Hook names + payload contracts (core emits)                                        |
| **028** | Error channel strategy       | Business errors in Result; framework errors as exceptions                          |
| **029** | MapBackend strategy          | Compat-owned backends; core uses stable map API                                    |
| **030** | DepKey policy                | TypeKey/NameKey + alias rules (deterministic identity)                             |
| **031** | Field capability absorption  | No facade; absorb capabilities into core contracts                                 |
| **032** | Compat boundary              | `di-effect-compat` is public; no core re-exports                                   |
| **033** | Cycle policy                 | Deterministic cycle handling + Lazy[T] rules                                       |

### Extension Boundary ADRs - Accepted

| ADR     | Decision                       | Notes                                                              |
| ------- | ------------------------------ | ------------------------------------------------------------------ |
| **034** | Pipeline DSL specification     | Extension-only PipelineSpec/StepSpec + metadata schema             |
| **035** | Orchestration adapter contract | Deterministic export ordering + parity tests; adapter policy rules |

---

## API Reference

> **Section Goal**: Understand the core APIs and type signatures.

### Decorator Terminology

> **Important**: The framework provides three decorators for different purposes.

| Decorator        | Purpose                     | Target       | ADR     |
| ---------------- | --------------------------- | ------------ | ------- |
| `@di.injectable` | Declare dependency function | **Function** | ADR-006 |
| `@di.pure`       | Wrap pure computation       | **Function** | ADR-006 |
| `@di.register`   | Register dependency class   | **Class**    | ADR-006 |

```python
## @di.injectable - decorate a function to declare dependencies
from di_effect_core.runtime.di import di
from di_effect_core.injector.core import Injector
from di_effect_core.markers.injection import Inject, Param
from di_effect_core.registry.scope import Scope
from di_effect_core.result.base import Result

di = di.use(Injector())


class Database:
    def query(self, sql: str) -> list:
        return []


@di.injectable
def get_users(db: Inject[Database], limit: Param[int] = 10) -> Result[Exception, list]:
    """Explicit dependency markers on parameters declare dependencies."""
    return Result.success(db.query(f"SELECT * FROM users LIMIT {limit}"))


## @di.register - decorate a class to register with injector
@di.register(scope=Scope.SINGLETON)
class UserRepository:
    """Explicit dependency markers on __init__ parameters declare dependencies."""

    def __init__(self, db: Inject[Database]) -> None:
        self.db = db
```

#### Injector API

```python
from typing import Any, Callable, Optional, Union

from di_effect_core.computation.core import Computation
from di_effect_core.injector.config import DIConfig
from di_effect_core.keys.core import DepKey
from di_effect_core.registry.scope import Scope
from di_effect_core.result.base import Result


class Injector:
    """DI injector (single-threaded)."""

    def __init__(self, config: Optional[DIConfig] = None) -> None:
        """Create injector."""

    def register(
        self,
        dep_key: Optional[DepKey] = None,
        factory: Optional[Callable[..., Any]] = None,
        *,
        scope: Scope = Scope.SINGLETON,
        override: bool = False,
    ):
        """Register a dependency or use as a class decorator."""

    def resolve(self, dep_key: DepKey) -> Any:
        """Resolve a single dependency."""

    def run(
        self,
        computation: Union[Computation, Callable[..., Any]],
        **overrides: Any,
    ) -> Result:
        """Execute a computation."""

        # Decorator APIs live in di_effect_core.runtime.di (ADR-006).
```

#### Effect API

```python
from typing import Callable, Generic, TypeVar

from di_effect_compat.attrs import frozen
from di_effect_core.types import R, E, T
from di_effect_core.result.base import Result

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

#### Result API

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

#### Scope Enum

```python
from enum import Enum


class Scope(Enum):
    SINGLETON = "singleton"  # One instance per process
    TRANSIENT = "transient"  # New instance each time
    REQUEST = "request"  # One instance per request/task
    SESSION = "session"  # One instance per session/tenant
```
