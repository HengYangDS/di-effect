---
Status: stable
Date: 2026-05-14
---

# Core Components

- **Status**: Active
- **Last Updated**: 2026-05-14
- **Reference map**: [Architecture Layers and Concurrency](../architecture-layers.md)
- **Back**: [Architecture Layers and Concurrency](../architecture-layers.md)

## Core Components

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
from di_effect_compat.runtime.map_backend import MapBackend
from di_effect_core.collections.pset import PSet
from di_effect_core.keys.core import DepKey


class DependencyGraph:
    # Immutable, persistent structures (ADR-001)
    _nodes: PSet[DepKey]
    _edges: MapBackend[DepKey, PSet[DepKey]]  # dependent -> dependencies
```

**Note**: Export direction is **dependency -> dependent** (ADR-018); internal storage can remain
dependent -> dependencies and be normalized via `_dependency_edges()`.

**Algorithms** (graphlib default; networkx optional for full cycle enumeration):

1. **Topological sort** (graphlib):

```python
from typing import List
from graphlib import TopologicalSorter, CycleError

from di_effect_core.exceptions.resolution.cycle import DependencyCycleError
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
from di_effect_core.injector.variants.core import Injector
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
from di_effect_core.injector.variants.core import Injector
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

import di_effect_compat.runtime.attrs as attrs
from di_effect_compat.runtime.map_backend import map_backend
from di_effect_core.exceptions.configuration.violation import ContractError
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
from di_effect_core.injector.variants.core import Injector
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
from di_effect_compat.runtime.attrs import frozen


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

**Performance target**: reduce reflection overhead (see
[Benchmark Guide](../../guides/perf/benchmarks.md))

#### Exception system - ADR-007

**Design**: Exceptions are implemented in di_effect_core.exceptions as the single source.

**Exception hierarchy**:

```python
from typing import Any
from di_effect_core.exceptions.foundation.base import Error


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

from di_effect_core.exceptions.resolution.missing import DependencyNotFoundError
from di_effect_core.registry.core import Registry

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
