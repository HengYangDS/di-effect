# 3. Layer 4: Injector - orchestration layer

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../01_CORE_TYPES_SPEC.md](../01_CORE_TYPES_SPEC.md)

> **Section Goal**: Implement the runtime orchestrator responsible for dependency resolution and
> computation execution.

### Layer 3: Registry/Scope\*\* handles dependency management and lifecycle; \*\*Layer 4: Injector

handles runtime orchestration and execution.

### 3.1 Design principles - ADR-004, ADR-005, ADR-012

The orchestration layer handles **dependency resolution and runtime execution**; dependency
management and lifecycle belong to Layer 3.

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

#### Diagram highlights (continued 3)

1. **Clear execution flow**: User computation -> resolve dependencies -> run -> return Result[E, T].
2. **Component separation**: Layer 3 manages registration and lifecycle, Layer 4 orchestrates and
   executes.
3. **Variant inheritance**: ThreadSafeInjector and AsyncInjector inherit the base class and add
   features.
4. **Return Result**: Follows ADR-004, business errors are returned explicitly.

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
| `SESSION`   | Session scope          | User or tenant state |

```python
"""Scope - dependency lifecycle strategy (ADR-005)."""

from enum import Enum
from di_effect_compat.attrs import frozen
from typing import Any, Callable


class Scope(Enum):
    SINGLETON = "singleton"
    TRANSIENT = "transient"
    REQUEST = "request"
    SESSION = "session"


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

    def add_edge(self, dependent: DepKey, dependency: DepKey) -> "DependencyGraph":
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
from di_effect_core.result.base import Result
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

    def register(
        self,
        dep_type: Type[T],
        factory: Callable[[], T],
        scope: Scope = Scope.SINGLETON,
    ) -> None:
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
        self._scope = ScopeManager(
            self._registry.get_global_version(), lock=threading.Lock()
        )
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

T = TypeVar("T")


class DIConfig:
    pass


from di_effect_core.registry.registry import Registry


class AsyncInjector:
    """Full async support."""

    def __init__(self, config: DIConfig = None) -> None:
        self._registry = Registry()
        self._scope = ScopeManager(
            self._registry.get_global_version(), lock=asyncio.Lock()
        )

    async def resolve(self, dep_type: Type[T], path: List[Type] = None) -> T:
        """Async resolve (supports sync/async factories)."""
        reg = self._registry.get(dep_type)
        if reg is None:
            raise DependencyNotFoundError(dep_type, [], self._registry)
        if asyncio.iscoroutinefunction(reg.factory):
            return await self._scope.get_instance_async(dep_type, reg, reg.factory)
        return await self._scope.get_instance_async(
            dep_type, reg, lambda: to_thread(reg.factory)
        )

    async def resolve_all(
        self, dep: Mapping[str, Type], overrides: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """Concurrent resolution (asyncio.gather)."""
        overrides = overrides or {}
        to_resolve = {k: v for k, v in dep.items() if k not in overrides}
        items = sorted(to_resolve.items(), key=lambda item: item[0])
        values = await asyncio.gather(*[self.resolve(t) for _name, t in items])
        resolved = {name: value for (name, _), value in zip(items, values)}
        return {**overrides, **resolved}
```

---
