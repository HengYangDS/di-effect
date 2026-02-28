# 5. API Reference

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../01_QUICK_START.md](../01_QUICK_START.md)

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
from di_effect_core.result.base import Result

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
from di_effect_core.result.base import Result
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
