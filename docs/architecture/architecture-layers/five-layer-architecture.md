---
Status: stable
Date: 2026-04-14
---

# Five-Layer Architecture - User View, Three Segments

- **Status**: Active
- **Last Updated**: 2026-03-24
- **Reference map**: [Architecture Layers and Concurrency](../architecture-layers.md)
- **Back**: [Architecture Layers and Concurrency](../architecture-layers.md)

## Five-Layer Architecture - User View, Three Segments

> **Section Goal**: Explain the five-layer model and the user-facing path.

### Architecture principle - ADR-002 + ADR-007

**Core idea**: Separate composition semantics from runtime, progressively adding responsibility
across five layers.

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart TB
  L0["Layer 0 Result"]
  L1["Layer 1 Effect"]
  L2["Layer 2 Compute"]
  L3["Layer 3 Registry"]
  L4["Layer 4 Injector"]
  L0 -->|"compose"| L1
  L1 -->|"metadata"| L2
  L2 -->|"lifecycle"| L3
  L3 -->|"orchestrate"| L4
  classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
  class L0,L1,L2,L3,L4 step
```

#### Layer 0: Result[E, T] - explicit error boundary

**Design constraints**:

- Success/failure are explicit branches.
- Exceptions are not captured implicitly (Safe API defines the boundary).
- Composition laws and observability are preserved (ADR-023).

#### Layer 1: Effect[R, E, T] - pure composition

**Design constraints**:

- Does not reference Injector.
- Does not hold dependency instances.
- Full monad laws (for the same ctx).
- `flat_map` returns Effect[R, E, U].

**Implementation**:

```python
from typing import Callable, Generic, TypeVar

from di_effect_compat.runtime.attrs import frozen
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

#### Layer 2: Computation[R, E, T] - policy wrapper over Effect + dependencies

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

from di_effect_compat.runtime.attrs import frozen, field
from di_effect_compat.runtime.map_backend import (
    MapBackend,
    MapBackendSelection,
    map_backend,
    select_map_backend,
)
from di_effect_compat.runtime.cache import cached_property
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

#### Layer 3: Dependency management

**Responsibility**:

- Unified dependency management via Registry/Scope/Provider
- Lifecycle control and caching strategy
- Stable resolution interface for Injector

#### Layer 4: Injector - runtime orchestration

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
        # Resolve dependencies
        resolved_dependencies = self.resolve_all(computation.dep, overrides)
        ctx = {**resolved_dependencies, **overrides}

        # Execute computation
        return computation.effect.run(ctx)

        # Incorrect: implicit exception capture (forbidden by ADR-004)
```

#### Layer interaction flow

**User code**:

```python
from di_effect_core.injector.variants.core import Injector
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

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart TB
  subgraph Build["1. Build comp"]
    direction TB
    B1["di.injectable"] --> B2["comp.from_fn"] --> B3["comp effect"]
  end
  subgraph Run["2. Run comp"]
    direction TB
    R1["injector.run"] --> R2["comp.dep"] --> R3["resolve_all"] --> R4["db instance"] --> R5["handler call"] --> R6["Result value"]
  end
  classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
  class B1,B2,B3,R1,R2,R3,R4,R5,R6 step
```
