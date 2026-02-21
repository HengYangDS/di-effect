# 02.01 - Core Type System Specification

- **Document Series**: 02 Type System (Part 1/2)
- **Previous**: [../01/02_CONCURRENCY_GRAPH.md](../01/02_CONCURRENCY_GRAPH.md)
- **Next**: [../02/02_ADVANCED_TYPES.md](../02/02_ADVANCED_TYPES.md)
- **Reading Time**: 25 minutes
- **Status**: Complete
- **Last Updated**: 2026-02-20
- **Reference map**: [../../guides/data-platform/00_INTRO/02_OVERVIEW.md](../../guides/data-platform/00_INTRO/02_OVERVIEW.md) (Dao -> Fa -> Shu -> Yong)

______________________________________________________________________

## This Document Covers

- Section 0. Layer 0: Result - explicit error boundary
- Section 1. Layer 1: Effect - pure composition
- Section 2. Layer 2: Computation - policy wrapper over Effect + dependencies
- Section 3. Layer 4: Injector - orchestration layer
- Section 4. Supporting types

______________________________________________________________________

## Target Audience

Developers who need to understand the framework type system and monad implementation.

______________________________________________________________________

## Prerequisites

- Read [../01/01_LAYERS_DSL.md](../01/01_LAYERS_DSL.md)

- Understand basic monad concepts

- Familiar with Python type annotations

- **Version**: 6.1 Final (ADR-driven)

- **Status**: Implementation Ready

______________________________________________________________________

## Document Notes

This document defines the complete DI + Effect type system based on all ADR decisions.

**Key ADRs applied**:

- ADR-001: Core Data Structure Immutability
- ADR-002: Five-Layer Effect Architecture
- ADR-004: Injector.run Return Semantics
- ADR-017: Higher-Kinded Types Simulation
- ADR-007: Framework Exceptions Taxonomy
- ADR-008: Backports Integration
- ADR-023: Result Type Definition

**Implementation note**: Use `di_effect_compat.attrs.frozen` in code to keep slots safe across Python 3.6-3.13; examples may show `@frozen` for brevity.

______________________________________________________________________

## 0. Layer 0: Result - explicit error boundary

> **Section Goal**: Define Result as the explicit error boundary so business failures are composable and exception boundaries are auditable.

**Core constraints**:

- Success/Failure are the only constructors.
- Combinators do not capture exceptions (Safe API is the explicit boundary).
- Metadata is immutable (consistent observability).

______________________________________________________________________

## 1. Layer 1: Effect - pure composition

> **Section Goal**: Define the pure functional Effect type, implement monad laws, and avoid dependency on the DI injector.

### 1.1 Design principles - ADR-002

The Effect layer is a **pure functional abstraction** and does not depend on the DI injector:

```python
from typing import Callable
from typing_extensions import TypeAlias

from di_effect_core.result.core import Result
from di_effect_core.types import R, E, T

Effect: TypeAlias = Callable[[R], Result[E, T]] # ctx + Result composition
```

```mermaid
%%{init: {"theme": "neutral", "flowchart": {"nodeSpacing": 24, "rankSpacing": 28, "padding": 4, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph EffectCore["Effect Core"]
 direction TB
 Pure["pure: T->Effect"]
 Map["map: T->U"]
 FlatMap["flat_map: T->Eff"]
 Run["run: R->Result"]
 end
 subgraph MonadLaws["Monad Laws"]
 direction TB
 Left["Left identity"]
 Right["Right identity"]
 Assoc["Associativity"]
 end
 Pure --> Map
 Map --> FlatMap
 FlatMap --> Run
 FlatMap -.validate.-> Left
 FlatMap -.validate.-> Right
 FlatMap -.validate.-> Assoc
 classDef layer1 fill:#fafafa,stroke:#424242,stroke-width:2px,color:#212121
 classDef layer2 fill:#f5f5f5,stroke:#616161,stroke-width:2px,color:#212121
 class Pure,Map,FlatMap,Run layer1
 class Left,Right,Assoc layer2
```

#### Diagram highlights

1. **Four monad operations**: pure lifts values, map transforms, flat_map chains, run executes.
1. **Law validation**: left identity, right identity, associativity guarantee correctness.
1. **Independent design**: Effect does not depend on the DI injector, preserving pure semantics.
1. **Strong composition**: flat_map enables chainable computation.

**Key takeaway**: Pure compositional abstraction (ctx + Result).

**Key properties**:

| Property      | Description                         | Validation     |
| ------------- | ----------------------------------- | -------------- |
| Monad laws    | Left/right identity + associativity | Unit tests     |
| Independence  | No Injector references              | Type checking  |
| Correctness   | flat_map returns Effect[R, E, U]    | Type signature |
| Async support | AsyncInjector handles execution     | ADR-010        |

### 1.2 Full type definition

**Core type signatures**:

| Method     | Type signature                              | Description         |
| ---------- | ------------------------------------------- | ------------------- |
| `pure`     | `T -> Effect[R, E, T]`                      | Value lift          |
| `map`      | `(T -> U) -> Effect[R, E, U]`               | Functor map         |
| `flat_map` | `(T -> Effect[R, E, U]) -> Effect[R, E, U]` | Monad flat_map      |
| `run`      | `R -> Result[E, T]`                         | Execute computation |

**Effect implementation** (\<= 30 lines of core code):

```python
"""Effect[R, E, T] - pure composition (ctx + Result)
ADR-002: separate Effect architecture
ADR-001: frozen for immutability
ADR-023: Result semantics
"""
from typing import Generic, Callable, TypeVar
from di_effect_compat.attrs import frozen
from di_effect_core.result.core import Result
from di_effect_core.types import R, E, T
U = TypeVar('U')

@frozen(slots=True)
class Effect(Generic[R, E, T]):
    """Pure composition of ctx + Result."""
    _fn: Callable[[R], Result[E, T]]

    @classmethod
    def pure(cls, value: T) -> 'Effect[R, E, T]':
        """Value lift: T -> Effect[R, E, T]."""
        return cls(lambda _ctx: Result.success(value))

    def map(self, f: Callable[[T], U]) -> 'Effect[R, E, U]':
        """Functor map: (T -> U) -> Effect[R, E, U]."""
        def _mapped(ctx: R) -> Result[E, U]:
            return self._fn(ctx).map(f)
        return Effect(_mapped)

    def flat_map(self, f: Callable[[T], 'Effect[R, E, U]']) -> 'Effect[R, E, U]':
        """Monad flat_map: (T -> Effect[R, E, U]) -> Effect[R, E, U]."""
        def _chained(ctx: R) -> Result[E, U]:
            result = self._fn(ctx)
            if result.is_success():
                return f(result.value)._fn(ctx)
            return result
        return Effect(_chained)

    def run(self, ctx: R) -> Result[E, T]:
        """Execute computation: Effect[R, E, T] -> Result[E, T]."""
        return self._fn(ctx)
```

> **Tip**: The full implementation includes apply, sequence, traverse, and more. See the source.

**Note**: Async execution is handled by AsyncInjector, together with explicit boundaries such as `safe/attempt` in `di_effect_core.result.safe`. Async Effect types are not in core.

### 1.3 Monad law validation

**Three laws**:

| Law            | Formula                                                               | Meaning                              |
| -------------- | --------------------------------------------------------------------- | ------------------------------------ |
| Left identity  | `pure(a).flat_map(f) == f(a)`                                         | pure does not change computation     |
| Right identity | `m.flat_map(pure) == m`                                               | pure is the right identity           |
| Associativity  | `m.flat_map(f).flat_map(g) == m.flat_map(lambda x: f(x).flat_map(g))` | Order of composition does not matter |

**Test code** (\<= 25 lines):

```python
# Left identity

from typing import Any
from di_effect_core.runtime.effect import Effect

def test_left_identity() -> Any:
    ctx: dict = {}
    def f(x: int) -> Effect[dict, Exception, int]:
        return Effect.pure(x * 2)

    assert Effect.pure(10).flat_map(f).run(ctx) == f(10).run(ctx)

# Right identity

def test_right_identity() -> Any:
    ctx: dict = {}
    m = Effect.pure(42)
    assert m.flat_map(Effect.pure).run(ctx) == m.run(ctx)

# Associativity

def test_associativity() -> Any:
    ctx: dict = {}
    def f(x: int) -> Effect[dict, Exception, int]:
        return Effect.pure(x + 1)

    def g(x: int) -> Effect[dict, Exception, int]:
        return Effect.pure(x * 2)

    m = Effect.pure(10)
    left = m.flat_map(f).flat_map(g)
    right = m.flat_map(lambda x: f(x).flat_map(g))

    assert left.run(ctx) == right.run(ctx)
```

______________________________________________________________________

## 2. Layer 2: Computation - policy wrapper over Effect + dependencies

> **Section Goal**: Add dependency metadata on top of Effect and implement lazy dependency analysis.

Computation is a policy wrapper over Effect, not an FP abstraction.

### 2.1 Design principles - ADR-002

Computation is an **extension of Effect** with dependency metadata:

```python
from typing import Generic, Tuple, TypeVar

from di_effect_compat.map_backend import MapBackend, map_backend
from di_effect_core.runtime.effect import Effect

R = TypeVar('R')
E = TypeVar('E')
T = TypeVar('T')

class Computation(Generic[R, E, T]):
    """Effect + dependency metadata + extensions."""
    effect: Effect[R, E, T]
    dep: MapBackend
    extensions: Tuple[object, ...]

    def __init__(self, effect: Effect[R, E, T]) -> None:
        self.effect = effect
        self.dep = map_backend()
        self.extensions = ()
```

```mermaid
%%{init: {"theme": "neutral", "flowchart": {"nodeSpacing": 24, "rankSpacing": 28, "padding": 4, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph EffectLayer["Effect Layer"]
 direction TB
 E["Effect[R, E, T]"]
 end
 subgraph CompLayer["CompLayer"]
 direction TB
 C["Computation[R,E,T]"]
 Dep["dep: MapBackend"]
 Ext["extensions: meta"]
 end
 subgraph Analysis["Analysis"]
 direction TB
 Sig["inspect.signature"]
 Hints["get_type_hints"]
 Filter["filter primitives"]
 end
 E --> C
 C --> Dep
 C --> Ext
 Dep --> Sig
 Sig --> Hints
 Hints --> Filter
 classDef layer1 fill:#fafafa,stroke:#424242,stroke-width:2px,color:#212121
 classDef layer2 fill:#f5f5f5,stroke:#616161,stroke-width:2px,color:#212121
 classDef layer3 fill:#eeeeee,stroke:#757575,stroke-width:2px,color:#212121
 class E layer1
 class C,Dep,Ext layer2
 class Sig,Hints,Filter layer3
```

#### Diagram highlights

1. **Composition pattern**: Computation wraps Effect and adds dependency metadata and extension hooks.
1. **Lazy analysis**: cached_property delays dependency analysis to avoid startup cost.
1. **Three-step extraction**: signature reflection -> type hints -> explicit marker parsing.
1. **Independence**: no Injector references, single responsibility.

**Key takeaway**: Effect is enhanced, not replaced.

**Key properties**:

| Property        | Implementation        | ADR     |
| --------------- | --------------------- | ------- |
| Effect wrapper  | Composition pattern   | ADR-002 |
| Lazy analysis   | cached_property       | ADR-008 |
| Independence    | No Injector reference | ADR-002 |
| Extension hooks | metadata/policy/hooks | ADR-002 |
| Composability   | map/flat_map          | ADR-002 |

### 2.2 Full type definition

**Core components**:

| Component               | Type                                         | Responsibility                 |
| ----------------------- | -------------------------------------------- | ------------------------------ |
| `effect`                | `Effect[R, E, T]`                            | Underlying computation         |
| `dep`                   | `MapBackend`                                 | Dependency map (immutable)     |
| `metadata`              | `MapBackend`                                 | Extension metadata (immutable) |
| `map_backend_selection` | `MapBackendSelection`                        | Explicit backend selection     |
| `policies`              | `Tuple[Policy, ...]`                         | Policy hooks                   |
| `hooks`                 | `Tuple[Hook, ...]`                           | Hook hooks                     |
| `from_function`         | `Callable[..., Result[E, T]] -> Computation` | Factory                        |
| `from_pure`             | `Callable[..., T] -> Computation`            | Wrap pure function into Result |

**Computation implementation** (\<= 30 lines of core code):

```python
"""Computation[R, E, T] - policy wrapper over Effect + dep + extensions
ADR-002: separate Effect/Computation layers
ADR-008: compat.cache.cached_property
ADR-023: Result semantics
"""
from typing import Generic, Callable, Dict, Any, Tuple
import inspect
from di_effect_compat.attrs import frozen, field
from di_effect_compat.cache import cached_property
from di_effect_compat.map_backend import MapBackend, MapBackendSelection, map_backend, select_map_backend
from di_effect_core.runtime.effect import Effect
from di_effect_core.exceptions.contract import ContractError
from di_effect_core.markers.kinds import KIND_CONFIG, KIND_INJECT, KIND_VALUE
from di_effect_core.markers.spec import parse_param_annotation
from di_effect_core.result.core import Result
from di_effect_core.types import R, E, T

@frozen(slots=True)
class Computation(Generic[R, E, T]):
    """Policy wrapper over Effect + dependency metadata + extension hooks."""
    _fn: Callable[..., Result[E, T]]
    effect: Effect[R, E, T]
    map_backend_selection: MapBackendSelection = field(
        factory=lambda: select_map_backend('auto'),
        kw_only=True,
        repr=False,
    )
    metadata: MapBackend = field(factory=map_backend)
    policies: Tuple[Any, ...] = ()
    hooks: Tuple[Any, ...] = ()

    @classmethod
    def from_function(cls, fn: Callable[..., Result[E, T]]) -> 'Computation[Dict[str, Any], E, T]':
        """Create Computation from user function (must return Result)."""
        def _run(ctx: Dict[str, Any]) -> Result[E, T]:
            value = fn(**ctx)
            if not isinstance(value, Result):
                raise ContractError('Computation must return Result')
            return value
        return cls(_fn=fn, effect=Effect(_run))

    @cached_property
    def dep(self) -> MapBackend:
        """Lazy dependency analysis (explicit markers only)."""
        from typing import get_type_hints
        sig = inspect.signature(self._fn)
        hints = get_type_hints(self._fn)

        dep_map = map_backend(selection=self.map_backend_selection)
        for name, _param in sig.parameters.items():
            if name not in hints:
                continue
            spec = parse_param_annotation(name, hints[name])
            if spec.kind in (KIND_INJECT, KIND_VALUE, KIND_CONFIG) and spec.target is not None:
                dep_map = dep_map.set(name, spec.target)
        return dep_map
```

> **Tip**: The full implementation includes map, flat_map, hooks, and policies. See the source.

______________________________________________________________________

## 3. Layer 4: Injector - orchestration layer

> **Section Goal**: Implement the runtime orchestrator responsible for dependency resolution and computation execution.

**Layer 3: Registry/Scope** handles dependency management and lifecycle; **Layer 4: Injector** handles runtime orchestration and execution.

### 3.1 Design principles - ADR-004, ADR-005, ADR-012

The orchestration layer handles **dependency resolution and runtime execution**; dependency management and lifecycle belong to Layer 3.

```text
Dependency management = Registry + Scope
Injector layer = Injector + Graph + Compiler
```

```mermaid
%%{init: {"theme": "neutral", "flowchart": {"nodeSpacing": 24, "rankSpacing": 28, "padding": 4, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph UserCode["User Code"]
 direction TB
 Comp["Computation[R,E,T]"]
 end
 subgraph DependencyManagement["Dep Management"]
 direction TB
 Registry["Registry"]
 Scope["Scope"]
 end
 subgraph InjectorLayer["InjectorLayer"]
 direction TB
 Injector["Injector"]
 Graph["DependencyGraph"]
 end
 subgraph Execution["Execution flow"]
 direction TB
 Resolve["resolve_all()"]
 Exec["run()"]
 Return["return Result"]
 end
 subgraph Variants["Variants"]
 direction TB
 Thread["ThreadSafeInjector"]
 Async["AsyncInjector"]
 end
 Comp --> Injector
 Injector --> Registry
 Injector --> Graph
 Registry --> Scope
 Injector --> Resolve
 Resolve --> Exec
 Exec --> Return
 Injector -.inherits.-> Thread
 Injector -.inherits.-> Async
 classDef layer1 fill:#fafafa,stroke:#424242,stroke-width:2px,color:#212121
 classDef layer2 fill:#f5f5f5,stroke:#616161,stroke-width:2px,color:#212121
 classDef layer3 fill:#eeeeee,stroke:#757575,stroke-width:2px,color:#212121
 classDef highlight fill:#e8eaf6,stroke:#5c6bc0,stroke-width:2px,color:#212121
 class Comp layer1
 class Injector,Graph layer2
 class Registry,Scope layer2
 class Resolve,Exec,Return layer3
 class Thread,Async highlight
```

#### Diagram highlights

1. **Clear execution flow**: User computation -> resolve dependencies -> run -> return Result[E, T].
1. **Component separation**: Layer 3 manages registration and lifecycle, Layer 4 orchestrates and executes.
1. **Variant inheritance**: ThreadSafeInjector and AsyncInjector inherit the base class and add features.
1. **Return Result**: Follows ADR-004, business errors are returned explicitly.

**Key takeaway**: The DI injector centrally manages dependencies.

**Key properties**:

| Property         | Description                                                   | ADR     |
| ---------------- | ------------------------------------------------------------- | ------- |
| Return Result    | run() returns Result[E, T]; framework errors raise exceptions | ADR-004 |
| Scope management | Singleton/Transient/Request/Session                           | ADR-005 |
| Thread safety    | ThreadSafeInjector optional                                   | ADR-012 |
| Async support    | AsyncInjector fully implemented                               | ADR-010 |

### 3.2 Core types

#### 3.2.1 Scope enum - ADR-005

**Scope types**:

| Scope       | Lifecycle              | Use                  |
| ----------- | ---------------------- | -------------------- |
| `SINGLETON` | Process-wide singleton | Database pool        |
| `TRANSIENT` | New instance per call  | Temporary objects    |
| `REQUEST`   | Request/task scope     | HTTP request context |
| `SESSION`   | Session/tenant scope   | User or tenant state |

```python
"""Scope - dependency lifecycle strategy (ADR-005)."""
from enum import Enum
from di_effect_compat.attrs import frozen
from typing import Any, Callable

class Scope(Enum):
    SINGLETON = 'singleton'
    TRANSIENT = 'transient'
    REQUEST = 'request'
    SESSION = 'session'

@frozen(slots=True)
class Registration:
    """Dependency registration info (ADR-001)."""
    factory: Callable[[], Any]
    scope: Scope
```

#### 3.2.2 DependencyGraph - ADR-001

**Design constraint**: Immutable persistent graph (pyrsistent); updates return new instances.

**Core methods**:

| Method             | Complexity | Description         |
| ------------------ | ---------- | ------------------- |
| `add_node/edge`    | O(1)       | Build-time addition |
| `topological_sort` | O(V+E)     | Topological sort    |
| `detect_cycles`    | O(V+E)     | Cycle detection     |

```python
"""DependencyGraph - dependency graph (ADR-001/ADR-033)."""
from typing import List
from graphlib import CycleError, TopologicalSorter

from di_effect_compat.attrs import frozen, field, evolve
from pyrsistent import pmap, pset, PMap, PSet

from di_effect_core.exceptions.cycle import DependencyCycleError
from di_effect_core.keys.core import DepKey

@frozen(slots=True)
class DependencyGraph:
    """Immutable graph with structural sharing."""

    _nodes: PSet[DepKey] = field(factory=pset)
    _edges: PMap[DepKey, PSet[DepKey]] = field(factory=pmap)

    def add_edge(self, dependent: DepKey, dependency: DepKey) -> 'DependencyGraph':
        """Add edge: dependency -> dependent (returns new graph)."""
        dependencies = self._edges.get(dependent, pset()).add(dependency)
        return evolve(
            self,
            _nodes=self._nodes.add(dependent).add(dependency),
            _edges=self._edges.set(dependent, dependencies),
        )

    def topological_sort(self) -> List[DepKey]:
        """Topological sort (graphlib / graphlib_backport)."""
        sorter = TopologicalSorter()
        for node in self._nodes:
            sorter.add(node)
        for dependent, dependencies in self._edges.items():
            sorter.add(dependent, *dependencies)
        try:
            return list(sorter.static_order())
        except CycleError as exc:
            cycle = list(exc.args[1]) if len(exc.args) > 1 else []
            raise DependencyCycleError(cycle + [cycle[0]] if cycle else [])
```

> **Tip**: The full implementation includes detect_cycles and to_mermaid. See the source.

#### 3.2.3 Injector - ADR-003, ADR-005

**Core responsibilities**:

| Responsibility        | Method       | Description                                               |
| --------------------- | ------------ | --------------------------------------------------------- |
| Register dependencies | `register()` | Add DepKey -> factory mapping (TypeKey shorthand allowed) |
| Resolve dependencies  | `resolve()`  | Get instances (with cycle detection)                      |
| Execute computation   | `run()`      | Return Result[E, T] (ADR-004)                             |

**Exception system** (ADR-007):

```python
"""DI errors (inherit di_effect_core.exceptions.Error)."""
from di_effect_core.exceptions.base import Error

class DependencyNotFoundError(Error):
    """Dependency not registered (with suggestions)."""
    pass

class DependencyCycleError(Error):
    """Cycle detection."""
    pass
```

**Injector implementation** (\<= 30 lines of core code):

```python
"""Injector - DI injector (ADR-003, ADR-005)."""
from typing import Callable, List, Type

from di_effect_core.computation.core import Computation
from di_effect_core.exceptions.cycle import DependencyCycleError
from di_effect_core.exceptions.missing import DependencyNotFoundError
from di_effect_core.graph.core import DependencyGraph
from di_effect_core.registry.registry import Registry
from di_effect_core.result.core import Result
from di_effect_core.registry.scope import Scope
from di_effect_core.scope.manager import ScopeManager
from di_effect_core.types import R, E, T

class DIConfig:
    pass

class Injector:
    """Single-thread DI injector."""

    def __init__(self, config: DIConfig = None) -> None:
        self._registry = Registry()
        self._graph = DependencyGraph()
        self._version = self._registry.get_global_version()
        self._scope = ScopeManager(self._version)

    def register(self, dep_type: Type[T], factory: Callable[[], T],
        scope: Scope = Scope.SINGLETON) -> None:
        """Register dependency."""
        self._registry.register(dep_type, factory, scope=scope)
        self._graph.add_node(self._type_to_key(dep_type))
        self._version = self._registry.get_global_version()

    def resolve(self, dep_type: Type[T], path: List[Type] = None) -> T:
        """Resolve dependency (with cycle detection)."""
        if dep_type in (path or []):
            raise DependencyCycleError(path + [dep_type])

        reg = self._registry.get(dep_type)
        if reg is None:
            raise DependencyNotFoundError(dep_type, [], self._registry)
        return self._scope.get_instance(dep_type, reg)

    def run(self, computation: Computation[R, E, T], **overrides) -> Result[E, T]:
        """Execute computation (ADR-004: return Result)."""
        resolved_dependencies = self.resolve_all(computation.dep, overrides)
        ctx = {**resolved_dependencies, **overrides}
        return computation.effect.run(ctx)
```

> **Tip**: The full implementation includes resolve_all and error suggestions. See the source.

#### 3.2.4 ThreadSafeInjector - ADR-012

**Use cases**: Flask/Django multithreading, worker thread pools

**Performance characteristics**:

| Metric        | Value               | Notes              |
| ------------- | ------------------- | ------------------ |
| Overhead      | ~5%                 | Write lock cost    |
| Concurrency   | \<100 threads       | Medium concurrency |
| Lock strategy | Scope writes locked | Reads lock-free    |

```python
"""ThreadSafeInjector - thread-safe injector (ADR-012)."""
import threading

from di_effect_core.injector.core import Injector
from di_effect_core.scope.manager import ScopeManager

class DIConfig:
    pass

class ThreadSafeInjector(Injector):
    """Lock-free reads, locked Scope writes."""

    def __init__(self, config: DIConfig = None) -> None:
        super().__init__(config)
        self._scope = ScopeManager(self._registry.get_global_version(), lock=threading.Lock())
```

#### 3.2.5 AsyncInjector - ADR-010

**Use cases**: FastAPI, aiohttp, async orchestration

**Core features**:

| Feature               | Implementation   | Notes                                 |
| --------------------- | ---------------- | ------------------------------------- |
| Concurrent resolution | `asyncio.gather` | Resolve multiple dependencies at once |
| Async lock            | `asyncio.Lock`   | Singleton safety                      |
| Sync compatibility    | `to_thread` shim | Support sync factories                |

```python
"""AsyncInjector - async DI injector (ADR-010)."""
import asyncio
from typing import Any, Dict, List, Mapping, Type, TypeVar
from di_effect_core.concurrency.asyncio import to_thread
from di_effect_core.exceptions.missing import DependencyNotFoundError
from di_effect_core.scope.manager import ScopeManager

T = TypeVar('T')

class DIConfig:
    pass
from di_effect_core.registry.registry import Registry

class AsyncInjector:
    """Full async support."""

    def __init__(self, config: DIConfig = None) -> None:
        self._registry = Registry()
        self._scope = ScopeManager(self._registry.get_global_version(), lock=asyncio.Lock())

    async def resolve(self, dep_type: Type[T], path: List[Type] = None) -> T:
        """Async resolve (supports sync/async factories)."""
        reg = self._registry.get(dep_type)
        if reg is None:
            raise DependencyNotFoundError(dep_type, [], self._registry)
        if asyncio.iscoroutinefunction(reg.factory):
            return await self._scope.get_instance_async(dep_type, reg, reg.factory)
        return await self._scope.get_instance_async(dep_type, reg, lambda: to_thread(reg.factory))

    async def resolve_all(self, dep: Mapping[str, Type], overrides: Dict[str, Any] = None) -> Dict[str, Any]:
        """Concurrent resolution (asyncio.gather)."""
        overrides = overrides or {}
        to_resolve = {k: v for k, v in dep.items() if k not in overrides}
        items = sorted(to_resolve.items(), key=lambda item: item[0])
        values = await asyncio.gather(*[self.resolve(t) for _name, t in items])
        resolved = {name: value for (name, _), value in zip(items, values)}
        return {**overrides, **resolved}
```

______________________________________________________________________

## 4. Supporting Types

> **Section Goal**: Define supporting types such as config, lazy loading, and execution plans.

### 4.1 DIConfig - ADR-013, ADR-016, ADR-036

**Configuration categories**:

| Category        | Option                  | Default                     | ADR     |
| --------------- | ----------------------- | --------------------------- | ------- |
| Compilation     | `auto_compile`          | `True`                      | ADR-013 |
| Compilation     | `compile_threshold`     | `2`                         | ADR-013 |
| Compilation     | `compile_cache_size`    | `1000`                      | ADR-013 |
| Compilation     | `plan_cache_policy`     | `'valid'`                   | ADR-013 |
| Compilation     | `plan_cache_auto_prune` | `False`                     | ADR-013 |
| Compilation     | `share_plan_cache`      | `False`                     | ADR-013 |
| Cache           | `use_global_cache`      | `False`                     | ADR-016 |
| Cache           | `cache_maxsize`         | `128`                       | ADR-016 |
| Cache           | `cache_ttl`             | `3600`                      | ADR-016 |
| Validation      | `strict_markers`        | `True` / `'warn'` / `False` | ADR-006 |
| Diagnostics     | `diagnostics_level`     | `'summary'`                 | ADR-007 |
| Compat          | `map_backend_mode`      | `None`                      | ADR-029 |
| Resource limits | `limits`                | `ResourceLimits()`          | ADR-036 |

```python
"""DIConfig - injector configuration (ADR-013, ADR-016, ADR-036)."""
from typing import Optional, Union

from di_effect_compat.attrs import frozen

@frozen(slots=True)
class ResourceLimits:
    """Resource limit settings (ADR-036)."""
    max_resolution_depth: Optional[int] = 100
    max_graph_size: Optional[int] = 10000
    max_singletons: Optional[int] = 10000
    resolution_timeout_ms: Optional[int] = 30000
    factory_timeout_ms: Optional[int] = 5000

@frozen(slots=True)
class DIConfig:
    """Injector configuration."""
    # Compilation config (ADR-013)
    auto_compile: bool = True
    compile_threshold: int = 2
    compile_cache_size: int = 1000
    plan_cache_policy: str = 'valid'
    plan_cache_auto_prune: bool = False
    share_plan_cache: bool = False

    # Cache config (ADR-016)
    use_global_cache: bool = False
    cache_maxsize: int = 128
    cache_ttl: int = 3600

    # Validation/diagnostics config
    strict_markers: Union[bool, str] = True  # True / False / 'warn'
    diagnostics_level: str = 'summary'
    map_backend_mode: Optional[str] = None

    # Resource limits (ADR-036)
    limits: ResourceLimits = ResourceLimits()
```

Note: when `diagnostics_level='debug'`, marker diagnostics include coverage stats
(`total`, `marked`, `unmarked`, `missing`, `coverage`). `plan_cache_policy='valid'`
prunes alias/registration drift only; `'compatible'` also prunes registry/graph
version drift. `plan_cache_auto_prune=True` applies this policy during plan
snapshots. `map_backend_mode` overrides the default MapBackend selection for
the process; use with care when multiple injectors share a runtime. Resource
limits accept `None` in `DIConfig.limits` to disable enforcement; timeout
values are guidance only unless enforced by wrappers.

### 4.2 Lazy[T] - break cycles

**Purpose**: Break bidirectional cycles.

```mermaid
%%{init: {"theme": "neutral", "flowchart": {"nodeSpacing": 24, "rankSpacing": 28, "padding": 4, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 A["ClassA"] -->|direct dependency| B["ClassB"]
 B -.lazy dependency.-> A
 classDef layer1 fill:#fafafa,stroke:#424242,stroke-width:2px,color:#212121
 classDef warning fill:#fff8e1,stroke:#ffa000,stroke-width:2px,color:#212121
 class A,B layer1
```

#### Diagram highlights

1. **Break cycles**: ClassA directly depends on B, B lazily depends on A.
1. **Dependency distinction**: solid edge is direct, dashed edge is Lazy.
1. **Bidirectional reference**: Lazy enables two-way references without cycles.

**Key takeaway**: Lazy is the standard way to break dependency cycles.

```python
"""Lazy[T] - lazy proxy (dependency: lazy-object-proxy)."""
from typing import Callable, Generic, Optional, Type, TypeVar, Any
from lazy_object_proxy import Proxy
from di_effect_core.markers.injection import Inject

T = TypeVar('T')

class Lazy(Generic[T]):
    """Create a lazy proxy to break cycles.

    Example:
    class A:
        def __init__(self, b: Inject['B']) -> None:
            self.b = b

    class B:
        def __init__(self, a: Lazy[Inject[A]]) -> None: # Lazy breaks the cycle
            self.a = a
    """
    def __init__(self, dep_type: Type[T], resolver: Callable[[], T]) -> None:
        self._dep_type = dep_type
        self._resolver = resolver
        self._instance: Optional[T] = None
        self._proxy: Optional[Proxy] = None

    def get(self) -> T:
        if self._instance is None:
            self._instance = self._resolver()
        return self._instance

    def __getattr__(self, name: str) -> Any:
        if self._proxy is None:
            self._proxy = Proxy(self.get)
        return getattr(self._proxy, name)
```

### 4.3 ExecutionPlan - ADR-013 compiler

**Performance target**: see `guides/perf/01_BENCHMARKS.md` (precompiled dependency resolution order).
**ExecutionPlan structure**:

- Stores the Computation and a stable tuple of dependency descriptors.
- Pre-splits dependencies into `precompiled`, `lazy`, and `dynamic` lists for hot-path execution.
- Validity is based on registry and graph versions.
- `run()` resolves dependencies via Injector; precompiled keys/registrations are used when available.

```python
"""ExecutionPlan - compiled execution plan (ADR-013)."""
from typing import Any, Optional, Tuple

from di_effect_compat.attrs import frozen
from di_effect_core.computation.core import Computation
from di_effect_core.injector.core import Injector
from di_effect_core.keys.core import DepKey
from di_effect_core.registry.registration import Registration
from di_effect_core.result.core import Result

@frozen(slots=True)
class ExecutionPlan:
    """Compiled execution plan (immutable)."""
    computation: Computation
    dependencies: Tuple['PlanDependency', ...]
    precompiled: Tuple[Tuple[str, DepKey, Registration], ...]
    lazy: Tuple[Tuple[str, DepKey], ...]
    dynamic: Tuple[Tuple[str, Any], ...]
    registry_version: int
    graph_version: int

    def is_valid(self, registry_version: int, graph_version: int) -> bool:
        """Check plan validity (version match)."""
        return self.registry_version == registry_version and self.graph_version == graph_version

    def run(self, injector: Injector, overrides: dict) -> Result:
        resolve_precompiled = injector._resolve_precompiled
        resolve_dependency = injector._resolve_dependency
        make_lazy = injector._make_lazy

        if overrides:
            resolved = {}
            for name, dep_key, reg in self.precompiled:
                if name in overrides:
                    continue
                resolved[name] = resolve_precompiled(dep_key, reg)
            for name, dep_key in self.lazy:
                if name in overrides:
                    continue
                resolved[name] = make_lazy(dep_key)
            for name, dep_type in self.dynamic:
                if name in overrides:
                    continue
                resolved[name] = resolve_dependency(dep_type)
            resolved.update(overrides)
            return self.computation.effect.run(resolved)

        resolved = {name: resolve_precompiled(dep_key, reg) for name, dep_key, reg in self.precompiled}
        if self.lazy:
            resolved.update({name: make_lazy(dep_key) for name, dep_key in self.lazy})
        if self.dynamic:
            resolved.update({name: resolve_dependency(dep_type) for name, dep_type in self.dynamic})
        return self.computation.effect.run(resolved)

@frozen(slots=True)
class PlanDependency:
    name: str
    dep_type: Any
    dep_key: Optional[DepKey]
    reg: Optional[Registration]
    is_lazy: bool = False
```

> **Note**: Sync parallel resolution is not in 1.x (ADR-014). ExecutionPlan only defines a stable resolve-and-call order.

> **Tip**: The execute method is described in the compiler section of ../04/01_COMPILATION_CACHE.md.

______________________________________________________________________

## Next Steps

Read [../02/02_ADVANCED_TYPES.md](../02/02_ADVANCED_TYPES.md) for:

- Type constraints and generic rules

- Variance rules

- Type system summary

- **Copyright**: (c) 2026 di-effect-core Project

- **License**: Apache 2.0

- **Maintenance**: Active Development
