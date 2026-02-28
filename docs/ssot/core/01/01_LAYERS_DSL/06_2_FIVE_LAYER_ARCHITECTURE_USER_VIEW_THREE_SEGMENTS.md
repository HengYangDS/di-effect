# 2. Five-Layer Architecture - User View, Three Segments

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../01_LAYERS_DSL.md](../01_LAYERS_DSL.md)

> **Section Goal**: Explain the five-layer model and the user-facing path.

### 2.1 Architecture principle - ADR-002 + ADR-007

**Core idea**: Separate composition semantics from runtime, progressively adding responsibility
across five layers.

```text
Result[E, T] # Layer 0: error boundary
 v composition semantics
Effect[R, E, T] # Layer 1: pure composition (ctx + Result)
 v add dependency metadata + extension hooks
Computation[R, E, T] # Layer 2: policy wrapper over Effect + dep + extensions
 v dependency management and lifecycle
Dependency management (Registry/Scope) # Layer 3: dependency management
 v orchestration
Injector.run(Computation[R, E, T]) # Layer 4: runtime orchestration -> Result[E, T]
```

### 2.2 Layer 0: Result[E, T] - explicit error boundary

**Design constraints**:

- Success/failure are explicit branches.
- Exceptions are not captured implicitly (Safe API defines the boundary).
- Composition laws and observability are preserved (ADR-023).

### 2.3 Layer 1: Effect[R, E, T] - pure composition

**Design constraints**:

- Does not reference Injector.
- Does not hold dependency instances.
- Full monad laws (for the same ctx).
- `flat_map` returns Effect[R, E, U].

**Implementation**:

```python
from typing import Callable, Generic, TypeVar

from di_effect_compat.attrs import frozen
from di_effect_core.result.base import Result
from di_effect_core.types import R, E, T

U = TypeVar("U")


@frozen
class Effect(Generic[R, E, T]):
    _fn: Callable[[R], Result[E, T]]

    def flat_map(self, f: Callable[[T], "Effect[R, E, U]"]) -> "Effect[R, E, U]":
        # Correct: return Effect[R, E, U]
        def _chained(ctx: R) -> Result[E, U]:
            result = self._fn(ctx)
            if result.is_success():
                return f(result.value)._fn(ctx)
            return result

        return Effect(_chained)

        # Incorrect: return Result[E, U] (loses Effect structure)
        # return self._fn(ctx).map(lambda value: f(value)._fn(ctx))
```

### 2.4 Layer 2: Computation[R, E, T] - policy wrapper over Effect + dependencies

Computation is a policy wrapper over Effect, not an FP abstraction; it carries dependency metadata
and extension hooks.

**Design constraints**:

- Wraps an Effect instance.
- Lazy dependency analysis (`cached_property`).
- Does not hold Injector references.
- Composable (`map`, `flat_map`).

**Implementation**:

```python
import inspect
from typing import Any, Callable, Generic, Tuple, get_type_hints

from di_effect_compat.attrs import frozen, field
from di_effect_compat.map_backend import (
    MapBackend,
    MapBackendSelection,
    map_backend,
    select_map_backend,
)
from di_effect_compat.cache import cached_property
from di_effect_core.runtime.effect import Effect
from di_effect_core.markers.kinds import KIND_CONFIG, KIND_INJECT, KIND_VALUE
from di_effect_core.markers.spec import parse_param_annotation
from di_effect_core.types import R, E, T


def analyze_signature(
    fn: Callable[..., Any], selection: MapBackendSelection
) -> MapBackend:
    sig = inspect.signature(fn)
    hints = get_type_hints(fn)
    deps = map_backend(selection=selection)
    for name, param in sig.parameters.items():
        if name not in hints:
            continue
        spec = parse_param_annotation(name, hints[name])
        if (
            spec.kind in (KIND_INJECT, KIND_VALUE, KIND_CONFIG)
            and spec.target is not None
        ):
            deps = deps.set(name, spec.target)
    return deps


@frozen
class Computation(Generic[R, E, T]):
    _fn: Callable[..., Any]
    effect: Effect[R, E, T]
    map_backend_selection: MapBackendSelection = field(
        factory=lambda: select_map_backend("auto"),
        kw_only=True,
        repr=False,
    )
    metadata: MapBackend = field(factory=map_backend)
    policies: Tuple[Any, ...] = ()
    hooks: Tuple[Any, ...] = ()

    @cached_property  # ADR-008: compat cache
    def dep(self) -> MapBackend:
        # Lazy analysis of self._fn signature
        return analyze_signature(self._fn, self.map_backend_selection)
```

### 2.5 Layer 3: Dependency management

**Responsibility**:

- Unified dependency management via Registry/Scope/Provider
- Lifecycle control and caching strategy
- Stable resolution interface for Injector

### 2.6 Layer 4: Injector - runtime orchestration

**Design constraints**:

- `run()` returns Result[E, T] (ADR-004)
- Framework errors raise `Error` subclasses (ADR-007)
- Business errors return Result explicitly
- Supports overrides

**Implementation**:

```python
from di_effect_core.computation.core import Computation
from di_effect_core.result.base import Result
from di_effect_core.types import R, E, T


class Injector:
    def run(self, computation: Computation[R, E, T], **overrides) -> Result[E, T]:
        # 1. Resolve dependencies
        resolved_dependencies = self.resolve_all(computation.dep, overrides)
        ctx = {**resolved_dependencies, **overrides}

        # 2. Execute computation
        return computation.effect.run(ctx)

        # Incorrect: implicit exception capture (forbidden by ADR-004)
```

### 2.7 Layer interaction flow

**User code**:

```python
from di_effect_core.injector.core import Injector
from di_effect_core.runtime.di import di
from di_effect_core.result.base import Result
from di_effect_core.markers.injection import Inject, Param

injector = Injector()
di = di.use(injector)


class User:
    def __init__(self, user_id: int) -> None:
        self.user_id = user_id


@di.register
class Database:
    def fetch_user(self, user_id: int) -> User:
        return User(user_id)


def handle_error(error: Exception) -> None:
    _ = error


def handle_success(user: User) -> None:
    _ = user


@di.injectable
def handler(db: Inject[Database], user_id: Param[int]) -> Result[Exception, User]:
    return Result.success(db.fetch_user(user_id))


result = injector.run(handler, user_id=1)
result.fold(handle_error, handle_success)
```

**Internal flow**:

```text
1. di.injectable(handler)
-> Computation.from_function(handler)
-> Computation(effect=Effect.from_function(handler), _fn=handler)

2. injector.run(computation, user_id=1)
-> computation.dep # {'db': Database}
-> injector.resolve_all({'db': Database})
-> {'db': <PostgresDB instance>}
-> handler(db=<PostgresDB>, user_id=1)
-> Result[Exception, User]
```

---
