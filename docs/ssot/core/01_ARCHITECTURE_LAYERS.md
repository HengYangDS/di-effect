# Architecture Layers and Concurrency

- **Last Updated**: 2026-03-23
- **Status**: Active

Five-layer architecture, DSL design, concurrency model, core components, data flow, and module dependencies.

---

# 01 This Document Covers

- Section 1. Architecture overview

- Section 2. Five-layer architecture

- Section 3. Concurrency model

- Section 4. Core components

- Section 5. Data flow

## 01 Prerequisites

- Read [Quick Start Guide](00_FRAMEWORK_OVERVIEW.md#00-quick-start) and
  [Examples and FAQ](00_FRAMEWORK_OVERVIEW.md#00-examples-and-faq)

- Understand basic Monad and DI concepts

- **Version**: 6.1 Final (ADR-aligned)

## 01 Document Notes

This document defines the complete DI + Effect framework architecture based on all ADR decisions.

**Key ADRs applied**:

- ADR-002: Five-Layer Effect Architecture
- ADR-010 + ADR-012: Concurrency model (Injector -> ThreadSafeInjector -> AsyncInjector)
- ADR-013: Progressive Execution Plan Compilation
- ADR-016: Cross-Injector Global Cache Strategy
- ADR-007: Framework Exceptions Taxonomy
- ADR-008: Backports Integration

## 01 Architecture Overview

> **Section Goal**: Present the full layered architecture from user code down to dependencies.

### Overall Architecture Diagram

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph Entry["User Entry"]
 direction TB
 subgraph UserCode["User Code"]
 direction TB
 UC1["Injectable"]
 UC2["Run"]
 end
 subgraph DSL["Public DSL"]
 direction TB
 DSL1["injectable"]
 DSL2["run"]
 DSL3["register"]
 end
 UC1 --> DSL1
 UC2 --> DSL2
 end
 subgraph CoreLayers["CoreLayers"]
 direction TB
 L0["Result[E, T]"]
 L1["Effect[R, E, T]"]
 L2["Computation[R,E,T]"]
 L3["Dep management"]
 L4["Injector"]
 L0 --> L1 --> L2 --> L3 --> L4
 end
 subgraph Concurrency["Concurrency"]
 direction TB
 T1["Injector"]
 T2["ThreadSafe Inj"]
 T3["Async Injector"]
 T1 --> T2 --> T3
 end
 subgraph Foundation["Foundation"]
 direction TB
 F1["pyrsistent"] --- F2["graphlib/networkx"] --- F3["cachetools"] --- F4["compat attrs"]
 end
 DSL1 --> L0
 DSL2 --> L0
 L4 --> T1
 T3 --> F2
 classDef layer1 fill:#fafafa,stroke:#424242,stroke-width:2px,color:#212121
 classDef layer2 fill:#f5f5f5,stroke:#616161,stroke-width:2px,color:#212121
 classDef layer3 fill:#eeeeee,stroke:#757575,stroke-width:2px,color:#212121
 class UC1,UC2 layer1
 class DSL1,DSL2,DSL3 layer1
 class L0,L1,L2,L3,L4 layer2
 class T1,T2,T3 layer2
 class F1,F2,F3,F4 layer3
```

#### Diagram highlights

1. **Clear layering**: five-layer architecture from user code to dependencies with explicit
   boundaries
1. **Five-layer path**: Layer 0 error boundary -> Layer 1 pure composition -> Layer 2 extension
   carrier -> Layer 3 dependency management -> Layer 4 orchestration
1. **Optional concurrency modes**: single-threaded -> thread-safe -> async, choose per scenario
1. **Isolation**: each layer depends only on lower layers, avoiding cycles and tight coupling

**Key takeaway**: Layered responsibilities ensure maintainability.

**Layer overview**:

- **User Code** - application layer, declares dependencies with `@di.injectable`
- **DSL Layer** - user-friendly API, hides internals
- **Five layers** - Layer 0 Result -> Layer 1 Effect -> Layer 2 Computation -> Layer 3 Dependency
  management -> Layer 4 Injector
- **Concurrency** - single-threaded -> multi-threaded (lock-free reads, locked Scope writes) ->
  async (`asyncio.gather`)
- **Foundation** - pyrsistent/graphlib/di_effect_compat modules (networkx optional) and other base
  dependencies

#### Layer responsibilities

| Layer         | Component                              | Responsibility                                                        | ADR     |
| ------------- | -------------------------------------- | --------------------------------------------------------------------- | ------- |
| **User Code** | Application code                       | Business logic, dependency definitions                                | -       |
| **DSL Layer** | di.\* API                              | User-facing API                                                       | -       |
| **Layer 0**   | Result[E, T]                           | Explicit error boundary                                               | ADR-023 |
| **Layer 1**   | Effect[R, E, T]                        | Pure composition (ctx + Result)                                       | ADR-002 |
| **Layer 2**   | Computation[R, E, T]                   | Extension metadata and policy attachment (policy wrapper over Effect) | ADR-002 |
| **Layer 3**   | Dependency management (Registry/Scope) | Dependency management and lifecycle                                   | ADR-005 |
| **Layer 4**   | Injector                               | Runtime orchestration and execution                                   | ADR-004 |

## 01 Five-Layer Architecture - User View, Three Segments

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

## 01 Concurrency Model

> **Section Goal**: Introduce the three-tier concurrency design from single-threaded to
> multi-threaded to async.

### Three-tier architecture - ADR-012, ADR-010

#### Tier 1: Injector (single-threaded)

- Default option
- No lock overhead
- Use for CLI tools and single-request scripts

##### Tier 2: ThreadSafeInjector (multi-threaded)

- Lock-free reads, Scope writes locked
- ScopeManager uses `threading.Lock`
- ~5% overhead (depends on write ratio)
- Use for Flask/Django, thread-pool jobs

##### Tier 3: AsyncInjector (async)

- `asyncio.gather` for concurrent resolution
- Scope writes use locks
- Local `to_thread` shim for sync factories
- Use for FastAPI, aiohttp, async orchestration

#### Choosing a concurrency strategy

**Decision tree**:

- **CLI / single-threaded scripts** -> `Injector` (default)
- **Multi-threaded web (Flask/Django)** -> `ThreadSafeInjector`
- Singleton/Request/Session writes are Scope-locked
- Transient is lock-free
- **Async web (FastAPI/aiohttp)** -> `AsyncInjector`
- `asyncio.gather` concurrent resolution
- Scope writes locked

#### Tier 1: Injector - single-threaded

**Implementation**:

```python
from typing import Type, TypeVar

from di_effect_core.exceptions.missing import DependencyNotFoundError

T = TypeVar("T")

class Injector:
    def resolve(self, dep_type: Type[T]) -> T:
        reg = self._registry.get(dep_type)
        if reg is None:
            raise DependencyNotFoundError(dep_type, [], self._registry)

        # ScopeManager handles instance cache and lifecycle
        return self._scope.get_instance(dep_type, reg)
```

**Characteristics**:

- No lock overhead
- Fastest performance
- Not multi-threaded-safe

#### Tier 2: ThreadSafeInjector - multi-threaded

**Implementation** (ADR-012: Scope writes locked):

```python
import threading

from di_effect_core.injector.core import Injector
from di_effect_core.scope.manager import ScopeManager

class ThreadSafeInjector(Injector):
    def __init__(self) -> None:
        super().__init__()
        # ThreadSafeInjector only configures a thread-safe Scope
        self._scope = ScopeManager(
            self._registry.get_global_version(), lock=threading.Lock()
        )
```

**Characteristics**:

- Thread-safe (Scope writes locked)
- Lock-free reads (immutable structure + copy-on-write)
- ~5% overhead (depends on write ratio)

**Use cases**:

- Flask/Django (multi-threaded WSGI)
- Background thread pool jobs
- Medium concurrency (< 100 threads)

#### Tier 3: AsyncInjector - async

**Implementation** (ADR-010):

```python
import asyncio
from typing import Any, Callable, Dict, Mapping, Type, TypeVar

from di_effect_core.concurrency.asyncio import to_thread  # local shim
from di_effect_core.exceptions.missing import DependencyNotFoundError
from di_effect_core.registry.registry import Registry
from di_effect_core.scope.manager import ScopeManager

T = TypeVar("T")

class AsyncInjector:
    def __init__(self) -> None:
        self._registry = Registry()
        self._scope = ScopeManager(
            self._registry.get_global_version(), lock=asyncio.Lock()
        )

    async def _call_factory(self, factory: Callable[[], Any]) -> Any:
        if asyncio.iscoroutinefunction(factory):
            return await factory()
        return await to_thread(factory)

    async def resolve(self, dep_type: Type[T]) -> T:
        reg = self._registry.get(dep_type)
        if reg is None:
            raise DependencyNotFoundError(dep_type, [], self._registry)
        return await self._scope.get_instance_async(dep_type, reg, self._call_factory)

    async def resolve_all(self, dep: Mapping[str, Type]) -> Dict[str, Any]:
        """Concurrent resolution."""
        items = sorted(dep.items(), key=lambda item: item[0])
        resolved_values = await asyncio.gather(*[self.resolve(t) for _name, t in items])
        return {name: value for (name, _), value in zip(items, resolved_values)}
```

**Characteristics**:

- Full async support
- `asyncio.gather` concurrent resolution (speedup targets in `guides/perf/01_BENCHMARKS.md`)
- local shim for `asyncio.to_thread` (not in compat modules)
- Non-blocking event loop

**Use cases**:

- FastAPI / Starlette
- aiohttp
- Async orchestration
- High concurrency (> 1000 connections)

#### Concurrency model comparison

| Model                | Resolution cost | Concurrency     | Use cases        |
| -------------------- | --------------- | --------------- | ---------------- |
| Injector             | Baseline        | Single-threaded | CLI, scripts     |
| ThreadSafeInjector   | Slight          | Medium (\<100)  | Flask, Django    |
| AsyncInjector        | Slight          | High (>1000)    | FastAPI, aiohttp |
| AsyncInjector.gather | I/O benefit     | Very high       | I/O-heavy        |

## 01 Core Components

> **Section Goal**: Detail the design and implementation of DependencyGraph, ScopeManager,
> ExecutionPlan, and more.

### DependencyGraph - ADR-001

**Responsibility**: Model dependencies and provide algorithms.

**Design constraints**:

- Immutable persistent graph (pyrsistent); updates return new instances
- O(V + E) algorithm complexity

**Data structures**:

```python
## DepKey = Union[TypeKey, NameKey] (ADR-030)
from pyrsistent.typing import PMap, PSet
from di_effect_core.keys.core import DepKey

class DependencyGraph:
    # Immutable, persistent structures (ADR-001)
    _nodes: PSet[DepKey]
    _edges: PMap[DepKey, PSet[DepKey]]  # dependent -> dependencies
```

**Note**: Export direction is **dependency -> dependent** (ADR-018); internal storage can remain
dependent -> dependencies and be normalized via `_dependency_edges()`.

**Algorithms** (graphlib default; networkx optional for full cycle enumeration):

1. **Topological sort** (graphlib):

```python
from typing import List
from graphlib import TopologicalSorter, CycleError

from di_effect_core.exceptions.cycle import DependencyCycleError
from di_effect_core.keys.core import DepKey

def topological_sort(self) -> List[DepKey]:
    """O(V + E) topological sort."""
    ts = TopologicalSorter()
    for node in self._nodes:
        ts.add(node)
    for dependent, dependencies in self._edges.items():
        ts.add(dependent, *dependencies)
    try:
        return list(ts.static_order())
    except CycleError as exc:
        cycle = list(exc.args[1]) if len(exc.args) > 1 else []
        raise DependencyCycleError(cycle + [cycle[0]] if cycle else [])
```

1. **Cycle detection** (graphlib; networkx optional for full lists):

```python
from typing import List
from graphlib import TopologicalSorter, CycleError
from di_effect_core.keys.core import DepKey

def detect_cycles(self) -> List[List[DepKey]]:
    """O(V + E) cycle detection."""
    ts = TopologicalSorter()
    for node in self._nodes:
        ts.add(node)
    for dependent, dependencies in self._edges.items():
        ts.add(dependent, *dependencies)
    try:
        list(ts.static_order())
        return []
    except CycleError as exc:
        cycle = list(exc.args[1]) if len(exc.args) > 1 else []
        return [cycle + [cycle[0]]] if cycle else []
```

1. **Mermaid export** (ADR-018):

```python
def _key_id(dep) -> str:
    return dep.__name__ if hasattr(dep, "__name__") else str(dep)

def _mermaid_id(dep) -> str:
    return f"n{abs(hash(_key_id(dep)))}"

def to_mermaid(self) -> str:
    """Export Mermaid definition."""
    lines = [
        '%%{init: {"theme": "base", "flowchart": {"curve": "basis", "padding": 25}}}%%',
        "flowchart TD",
    ]
    for node in sorted(self._nodes, key=_key_id):
        node_id = _mermaid_id(node)
        node_label = _key_id(node)
        lines.append(f' {node_id}["{node_label}"]')
    for dep, dependent in sorted(
        self._dependency_edges(), key=lambda e: (_key_id(e[0]), _key_id(e[1]))
    ):
        lines.append(
            f" {_mermaid_id(dep)} --> {_mermaid_id(dependent)}"
        )  # ADR-018: dependency -> dependent
    return "\n".join(lines)
```

#### ScopeManager - ADR-005

**Responsibility**: Manage dependency lifecycles.

**Four scopes**:

1. **SINGLETON** (global singleton):

```python
## Process-wide singleton
## Created once, cached until process ends
from di_effect_core.injector.core import Injector
from di_effect_core.registry.scope import Scope

class Database:
    pass

class PostgresDB(Database):
    pass

injector = Injector()

injector.register(Database, lambda: PostgresDB(), Scope.SINGLETON)
```

1. **TRANSIENT** (new each time):

```python
## New instance per resolve
## No caching
from di_effect_core.injector.core import Injector
from di_effect_core.registry.scope import Scope

class Request:
    pass

injector = Injector()

injector.register(Request, lambda: Request(), Scope.TRANSIENT)
```

1. **REQUEST** (request/task scope):

```python
## Request-level singleton (isolated by contextvars)
## Reused within a request, isolated across requests

from typing import Any, Optional
from contextlib import contextmanager
from contextvars import ContextVar
from threading import Lock

from di_effect_compat import attrs
from di_effect_compat.map_backend import map_backend
from di_effect_core.exceptions.contract import ContractError
from di_effect_core.scope.context import ScopeContext

@attrs.frozen
class SessionToken:
    _state: "_SessionState" = attrs.field(alias="_state")

    @property
    def scope(self) -> ScopeContext:
        return self._state.scope

@attrs.mutable
class _SessionState:
    scope: ScopeContext

_current_request_scope: ContextVar[Optional[ScopeContext]] = ContextVar(
    "request_scope", default=None
)
_current_session_scope: ContextVar[Optional[_SessionState]] = ContextVar(
    "session_scope", default=None
)

class ScopeManager:
    def __init__(self, version_id: int, lock: Lock = None) -> None:
        self._version_id = version_id
        self._singletons = map_backend()
        self._lock = lock or Lock()

    def assert_version(self, version_id: int) -> None:
        if version_id != self._version_id:
            raise ContractError("Scope version mismatch")

    def get_singleton(self, dep_type: Any, factory: Any) -> Any:
        if dep_type in self._singletons:
            return self._singletons[dep_type]
        with self._lock:
            if dep_type in self._singletons:
                return self._singletons[dep_type]
            instance = factory()
            self._singletons = self._singletons.set(dep_type, instance)
            return instance

    def get_request(self, dep_type: Any, factory: Any) -> Any:
        current = _current_request_scope.get()
        if current is None:
            raise RuntimeError("No active request scope. Use enter_scope().")
        instance = current.get(dep_type)
        if instance is not None:
            return instance
        instance = factory()
        _current_request_scope.set(current.set(dep_type, instance))
        return instance

    def get_session(self, dep_type: Any, factory: Any) -> Any:
        state = _current_session_scope.get()
        if state is None:
            raise RuntimeError("No active session scope. Use bind_session().")
        current = state.scope
        instance = current.get(dep_type)
        if instance is not None:
            return instance
        instance = factory()
        state.scope = current.set(dep_type, instance)
        return instance

    @contextmanager
    def enter_scope(self, **bindings: Any) -> Any:
        parent = _current_request_scope.get()
        scope_context = ScopeContext(_parent=parent)
        for key, value in bindings.items():
            scope_context = scope_context.set(key, value)
        token = _current_request_scope.set(scope_context)
        try:
            yield scope_context
        finally:
            _current_request_scope.reset(token)

    def new_session(self, **bindings: Any) -> SessionToken:
        parent_state = _current_session_scope.get()
        parent_scope = parent_state.scope if parent_state is not None else None
        scope_context = ScopeContext(_parent=parent_scope)
        for key, value in bindings.items():
            scope_context = scope_context.set(key, value)
        return SessionToken(_SessionState(scope=scope_context))

    @contextmanager
    def bind_session(self, token: SessionToken) -> Any:
        token_var = _current_session_scope.set(token._state)
        try:
            yield token._state.scope
        finally:
            _current_session_scope.reset(token_var)

    def clear_session(self, token: Optional[SessionToken] = None) -> Any:
        state = token._state if token is not None else _current_session_scope.get()
        if state is None:
            return
        state.scope = ScopeContext()
```

1. **SESSION** (session scope; per tenant/user):

```python
## Session-level singleton (reused across requests, supports explicit clear_session)
from di_effect_core.injector.core import Injector
from di_effect_core.registry.scope import Scope

class TenantState:
    pass

injector = Injector()

injector.register(TenantState, lambda: TenantState(), Scope.SESSION)
```

#### ExecutionPlan compiler - ADR-013

**Responsibility**: Compile Computation into an optimized execution plan.

**Compilation strategy**: Progressive auto-compilation with pre-split dependency lists

```python
from typing import Callable, Dict, Optional

from cachetools import LRUCache

from di_effect_core.computation.core import Computation
from di_effect_core.compiler.core import compile_execution_plan
from di_effect_core.result.base import Result
from di_effect_core.types import R, E, T
from di_effect_compat.attrs import frozen

@frozen(slots=True)
class PlanCacheEntry:
    plan: object
    compile_ms: float

def _comp_key(computation: Computation) -> object:
    return getattr(computation, "_fn", computation)

class Injector:
    def __init__(self) -> None:
        self._call_counts: Dict[Callable, int] = {}
        self._plan_cache: LRUCache = LRUCache(maxsize=self._config.compile_cache_size)

    def run(self, computation: Computation[R, E, T], **overrides) -> Result[E, T]:
        comp_key = _comp_key(computation)

        # Check compiled plan
        entry: Optional[PlanCacheEntry] = self._plan_cache.get(comp_key)
        if entry and entry.plan.is_valid(
            self._registry.get_global_version(), self._graph.get_version()
        ):
            return entry.plan.run(self, overrides)

        # Interpret
        result = self._interpret(computation, **overrides)

        # Progressive compilation
        self._call_counts[comp_key] = self._call_counts.get(comp_key, 0) + 1
        if self._call_counts[comp_key] >= self._config.compile_threshold:
            # Normalize unordered inputs to ensure plan stability
            plan = compile_execution_plan(
                computation,
                registry=self._registry,
                registry_version=self._registry.get_global_version(),
                graph_version=self._graph.get_version(),
            )
            self._plan_cache[comp_key] = PlanCacheEntry(plan=plan, compile_ms=0.0)

        return result
```

**Compilation optimizations**:

1. Pre-split dependencies into `precompiled`, `lazy`, `dynamic` lists
1. Pre-resolve keys/registrations for non-lazy deps (avoid registry lookup)
1. Plan normalization (stable ordering, avoid dict order effects)

**Performance target**: reduce reflection overhead (see `guides/perf/01_BENCHMARKS.md`)

#### Exception system - ADR-007

**Design**: Exceptions are implemented in di_effect_core.exceptions as the single source.

**Exception hierarchy**:

```python
from typing import Any
from di_effect_core.exceptions.base import Error

class DependencyNotFoundError(Error):
    """Dependency not registered."""

    def __init__(self, dep_type: Any, path: Any, registry: Any) -> None:
        suggestions = self._generate_suggestions(dep_type, registry)
        super().__init__(
            f"Cannot resolve {dep_type.__name__}",
            code="DI001",
            dep_type=dep_type.__name__,
            path=" -> ".join(t.__name__ for t in path),
            suggestions=suggestions,
        )

class DependencyCycleError(Error):
    """Circular dependency."""

    code = "DI002"

class InvalidScopeError(Error):
    """Invalid scope."""

    code = "DI003"
```

**Advanced features** (inherited automatically):

```python
## Fluent API
import logging

from di_effect_core.exceptions.missing import DependencyNotFoundError
from di_effect_core.registry.registry import Registry

logger = logging.getLogger(__name__)

class Database:
    pass

registry = Registry()
registry_size = 0
suggestions = ["DatabasePool"]

error = DependencyNotFoundError(Database, [], registry).with_context(
    registry_size=registry_size,
    suggestion_count=len(suggestions),
)

## Hook integration (ADR-027 event taxonomy)
## - di.resolve.error (dependency resolution failure)
## - di.computation.end (computation completion)

## Structured logs
logger.error(error.to_log_dict())
## {'error_type': 'DependencyNotFoundError',
##  'error_code': 'DI001',
##  'path': ['UserService', 'Database']}
```

## 01 Data Flow

> **Section Goal**: Show the full data flow for registration, execution, and async resolution.

### Dependency registration flow

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 A["register"] --> B["Registry"]
 B --> C["Graph"]
 C --> D["Version++"]
 classDef layer1 fill:#fafafa,stroke:#424242,stroke-width:2px,color:#212121
 classDef layer2 fill:#f5f5f5,stroke:#616161,stroke-width:2px,color:#212121
 class A,B layer1
 class C,D layer2
```

#### Diagram highlights (continued)

1. **Simple registration flow**: register -> Registry -> Graph -> version, 4 steps
1. **Version management**: increment on each registration for plan invalidation
1. **Graph sync**: registration updates the dependency graph immediately

**Key takeaway**: Registration takes effect immediately.

#### Execution flow - not compiled

**User call**: `result = injector.run(handler, user_id=1)`

1. **Computation.dep** (lazy)

- `inspect.signature(handler)`
- Extract `{'db': Database, 'cache': Cache}`
- `cached_property` caches the result

1. **Injector.resolve_all**

- `resolve(Database)`: cycle check -> registration check -> SINGLETON cache -> `factory()` ->
  `<PostgresDB>`
- `resolve(Cache)`: `factory()` -> `<RedisCache>`

1. **Execute**: `handler(db=<PostgresDB>, cache=<RedisCache>, user_id=1)`
1. **Return**: `Result[Exception, User]` (ADR-004)

Note: `RedisCache` is illustrative; any Redis-protocol engine (for example, Dragonfly) works when
you stay within core Redis commands.

#### Execution flow - compiled, ADR-013

**User call**: `result = injector.run(handler, user_id=1)` (3rd+ call)

1. **Check compiled cache**

- `comp_key = _comp_key(handler)`
- `entry = _plan_cache.get(comp_key)` -> hit
- `entry.plan.is_valid(registry_version, graph_version)?` -> yes (version match)

1. **ExecutionPlan.run**

- Resolve precompiled deps via cached `DepKey` + `Registration`
- Resolve lazy deps via `Lazy[T]` wrappers
- Resolve dynamic deps via normal Injector path
- Apply overrides and run the computation

1. **Return**: `Result[Exception, User]` - avoid reflection; speedup targets in
   `guides/perf/01_BENCHMARKS.md`

#### Async execution flow - ADR-010

**User call**: `result = await async_injector.run(async_handler, user_id=1)`

1. **AsyncInjector.resolve_all** (concurrent)

- `asyncio.gather` runs in parallel:
- `await resolve(Database)`: Scope write lock -> `await factory()` -> `<PostgresDB>`
- `await resolve(Cache)`: `await factory()` -> `<RedisCache>`
- Benefit: targeted speedup via I/O overlap (see `guides/perf/01_BENCHMARKS.md`)

1. **Execute**: `await async_handler(db=<PostgresDB>, cache=<RedisCache>, user_id=1)`
1. **Return**: `Result[Exception, User]`

## 01 Architecture Layers and DSL

- **Document Series**: 01 Architecture (Part 1/2)
- **Previous**: [Examples and FAQ](00_FRAMEWORK_OVERVIEW.md#00-examples-and-faq)
- **Next**: [Module Dependencies and Extensions](#01-module-dependencies-and-extensions)
- **Reading Time**: 25 minutes

### Section Index

This document is split into focused sections:

- This Document Covers
- Target Audience
- Prerequisites
- Document Notes
- Architecture Overview
- Five-Layer Architecture - User View, Three
  Segments
- Concurrency Model
- Core Components
- Data Flow
- Next Steps

For cross-links and navigation, use the section index above.

## 01 Module Dependencies and Extensions

- **Document Series**: 01 Architecture (Part 2/2)
- **Previous**: [Architecture Layers and DSL](#01-architecture-overview)
- **Next**: [Core Type System Specification](02_TYPE_SYSTEM.md)
- **Reading Time**: 20 minutes

### This Document Covers

- Section 6. Module dependencies
- Section 7. Extension points
- Section 8. Design constraints

### Target Audience

Developers who need to understand the internal module layout and extension mechanisms.

### Prerequisites

- Read [Architecture Layers and DSL](#01-architecture-overview)
- Understand the five-layer architecture and concurrency model

### Module Dependencies

> **Section Goal**: Show internal module structure and external dependencies.

#### Internal module structure

**`packages/di-effect-core/src/di_effect_core/`** modules:

- **`__init__.py`** - public API exports
- Exports: `Result`, `Effect`, `Computation`, `Injector`, `ThreadSafeInjector`, `AsyncInjector`,
  `Scope`, `Error`, `Lazy`
- TypeVars are **not** re-exported; import from `di_effect_core.types` (ADR-009)
- **`types.py`** - core TypeVar registry (ADR-009)
- **`typing/`** - typing helpers (see `typing/utils.py`)
- **`result/`** - Layer 0: Result[E, T]
- Modules: `base.py`, `safe.py`, `logging.py`, `combinators.py`, `outcomes.py`, `inspectors.py`,
  `helpers.py`
- Dependencies: `di_effect_compat` (compat modules), `pyrsistent`

**Continued**:

- **`runtime/`** - Layer 1: Effect[R, E, T]
- Modules: `effect.py`, `di.py`, `lazy.py`, `wrapping.py`
- **`computation/`** - Layer 2: Computation[R, E, T]
- Module: `core.py`
- **`registry/`** - Layer 3: Registry metadata
- Modules: `registry.py`, `builder.py`, `registration.py`, `scope.py`
- **`scope/`** - Layer 3: Scope lifecycle + context
- Modules: `manager.py`, `state.py`, `context.py`, `builder.py`, `sync_ops.py`, `async_ops.py`

**Continued**:

- **`injector/`** - Layer 4: Injector
- Modules: `core.py`, `threading.py`, `asyncio.py`, `resolution.py`, `config.py`, `metrics.py`
- Subpackages: `plan_cache/`, `plan_ops/`, `resolve_ops/`
- **`graph/`** - DependencyGraph
- Modules: `core.py`, `models.py`
- **`exceptions/`** - Exception system (ADR-007)
- Modules: `base.py`, `missing.py`, `cycle.py`, `resource.py`, `scope.py`, `contract.py`,
  `injection.py`, `optional.py`, `config.py`
- **`compiler/`** - ExecutionPlan and spec plan (ADR-013)
- Modules: `core.py`, `spec_plan.py`

**Support modules**:

- **`hooks/`**, **`keys/`**, **`policy/`**, **`config/`**, **`diagnostics/`**, **`serde/`**,
  **`optional/`**, **`concurrency/`**, **`collections/`**, **`markers/`**, **`normalize/`**,
  **`events/`**
- **OpenTelemetry plugin** - extension-only
  (`packages/di-effect-observability/src/di_effect_observability/plugins/opentelemetry.py`)

#### Dependency graph

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 72.0, "padding": 14.0, "rankSpacing": 88.0}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph CoreLayers["Core Layers"]
 direction TB
 subgraph Layer0["Layer 0"]
 direction TB
 result_base["result/base.py"]
 end
 subgraph Layer1["Layer 1"]
 direction TB
 effect_runtime["runtime/effect.py"]
 end
 subgraph Layer2["Layer 2"]
 direction TB
 computation_core["comp/core.py"]
 end
 subgraph Layer3["Layer 3"]
 direction TB
 registry_core["registry/reg.py"]
 scope_manager["scope/manager.py"]
 end
 subgraph Layer4["Layer 4"]
 direction TB
 injector_core["injector/core.py"]
 compiler_core["compiler/core.py"]
 end
 end
 subgraph Support["Support"]
 direction TB
 graph_core["graph/core.py"]
 exceptions_base["exceptions/base.py"]
 end
 subgraph External["External"]
 direction TB
 compat_attrs["di_effect_compat"]
 pyrsistent["pyrsistent"]
 end
 result_base --> effect_runtime --> computation_core --> injector_core
 computation_core --> registry_core
 registry_core --> injector_core
 scope_manager --> injector_core
 graph_core --> injector_core
 exceptions_base --> injector_core
 effect_runtime --> compat_attrs
 result_base --> compat_attrs
 result_base --> pyrsistent
 graph_mod --> pyrsistent
 classDef layer1 fill:#fafafa,stroke:#424242,stroke-width:2px,color:#212121
 classDef layer2 fill:#f5f5f5,stroke:#616161,stroke-width:2px,color:#212121
 classDef layer3 fill:#eeeeee,stroke:#757575,stroke-width:2px,color:#212121
 class result_core,effect,computation layer1
 class registry,scope layer2
 class injector,compiler,graph_mod,exceptions layer3
 class compat_attrs,pyrsistent layer3
```

Note: Lazy dependencies are recorded as edges but are excluded from topological sort and cycle
detection; graph exports do not annotate lazy edges.

#### External dependencies - pyproject.toml

**Core dependencies** (design baseline):

| Package                                       | Purpose                                           | ADR             |
| --------------------------------------------- | ------------------------------------------------- | --------------- |
| **attrs** (import via di_effect_compat.attrs) | frozen value object; faster than dataclasses      | ADR-001         |
| **pyrsistent**                                | immutable data structures (pmap, pset)            | ADR-001         |
| **graphlib** (networkx optional)              | graph algorithms (topological_sort, cycles)       | ADR-018         |
| **lazy-object-proxy**                         | lazy proxy (Lazy[T])                              | auto-accepted   |
| **wrapt**                                     | decorator signature preservation                  | auto-accepted   |
| **makefun**                                   | dynamic function creation (constructor injection) | ADR-006         |
| **cachetools**                                | global cache (TTLCache)                           | ADR-016         |
| **pluggy**                                    | hook system (event extension points)              | ADR-011/ADR-015 |

> **Note**: graphlib is the default for topological sort and deterministic cycle detection; networkx
> is optional for advanced diagnostics (full cycle enumeration). graphlib uses the stdlib import
> path (older versions depend on graphlib_backport) and is not wrapped by compat modules.

**Internal dependency example**:

```python
from di_effect_compat.cache import cache, cached_property  # ADR-008

class SignatureCache:
    @cached_property
    def signature(self) -> str:
        return "sig"

@cache
def normalize_name(name: str) -> str:
    return name.strip()
```

### Extension Points

> **Section Goal**: Explain how to extend the framework via Protocols, Hooks, and decorators.

#### Protocol-based extension

Users can extend functionality by implementing Protocols:

```python
from typing import Any
from typing_extensions import Protocol
from di_effect_core.keys.core import DepKey
from di_effect_core.computation.core import Computation
from di_effect_core.compiler.core import ExecutionPlan

## Custom scope strategy
class ScopeStrategy(Protocol):
    def get_instance(self, dep_key: DepKey) -> Any:
        raise NotImplementedError("ScopeStrategy.get_instance must be implemented")

    def cache_instance(self, dep_key: DepKey, instance: Any) -> None:
        raise NotImplementedError("ScopeStrategy.cache_instance must be implemented")

## Custom compiler
class Compiler(Protocol):
    def compile(self, computation: Computation) -> ExecutionPlan:
        raise NotImplementedError("Compiler.compile must be implemented")

## Custom resolver
class Resolver(Protocol):
    def can_resolve(self, dep_key: DepKey) -> bool:
        raise NotImplementedError("Resolver.can_resolve must be implemented")

    def resolve(self, dep_key: DepKey) -> Any:
        raise NotImplementedError("Resolver.resolve must be implemented")
```

#### Hook extension - ADR-027

```python
## Reuse di_effect_core hook system
from typing import Any
from di_effect_core.events.envelope import EventEnvelope
from di_effect_core.hooks.core import hookimpl

class TracingPlugin:
    @hookimpl
    def on_event(self, event: EventEnvelope) -> Any:
        if event.name != "di.resolve.error":
            return
        error_message = event.payload.get("error")
        if error_message:
            self.tracer.record_error(RuntimeError(str(error_message)))
```

#### Decorator extension

```python
from typing import Any
from di_effect_core.runtime.di import di
from di_effect_core.result.base import Result

def my_decorator(func: Any) -> Any:
    @di.injectable
    def wrapper(*args: Any, **kwargs: Any) -> Result[Exception, Any]:
        # Custom logic
        result = func(*args, **kwargs)
        return result

    return wrapper
```

### Design Constraints

#### Must-follow constraints

1. **One-way dependencies**: Layer N can only depend on Layer N-1
1. **Immutability**: Result/Effect/Computation are immutable (di_effect_compat.attrs.frozen)
1. **Type safety**: 100% RUN-90
1. **No exception leakage**: framework errors inherit from Error

#### Performance constraints - ADR targets

| Metric               | Not compiled         | Compiled              | ADR           |
| -------------------- | -------------------- | --------------------- | ------------- |
| DI resolution        | Baseline             | BENCHMARK_SPEC target | ADR-013       |
| Compilation overhead | -                    | Low (one-time)        | ADR-013       |
| Memory growth        | < 5%                 | < 5%                  | ADR-001       |
| Startup time         | Lazy load, no impact | -                     | auto-accepted |

#### Compatibility constraints

1. **Python versions**: 3.6-3.13 (full support via compat modules, ADR-008)

- `graphlib` uses stdlib import path (older versions depend on graphlib_backport)
- `asyncio.to_thread` uses a local shim (not in compat modules)
- `@cached_property` -> `di_effect_compat.cache.cached_property`
- `contextvars` uses same module name (3.6 uses backport)

1. **asyncio**: compatible with 3.6-3.13 event loops (ADR-010)
1. **typing**: use typing_extensions for generic support
1. **Backward compatibility**: existing exceptions API preserved (ADR-007)

### Summary

This architecture fully implements the ADR decisions:

1. **Five-layer architecture** (ADR-002)

- Clear responsibility boundaries
- Composition semantics decoupled from runtime

1. **Three-tier concurrency** (ADR-012, ADR-010)

- Injector -> ThreadSafeInjector -> AsyncInjector
- Progressive complexity

1. **Advanced features** (ADR-013, ADR-016, ADR-008, ADR-007)

- Progressive compilation (speedup targets in `guides/perf/01_BENCHMARKS.md`)
- Optional global cache
- Framework errors inherit Error
- Unified compat module import path

1. **Performance optimization**

- pyrsistent (immutability + structural sharing)
- lightweight graph algorithms (Kahn + DFS)
- cachetools (TTL cache)
- compat.cache.cache (signature cache)

### Next Steps

Read [Core Type System Specification](02_TYPE_SYSTEM.md) for full type definitions and
monad
laws.

- **Copyright**: (c) 2026 di-effect Project
- **License**: Apache 2.0
- **Maintenance**: Active Development
