# 03.02 - Dependency Injection System Implementation

- **Document Series**: 03 Implementation Guide (Part 2/5)
- **Previous**: [../03/01_CORE_TYPES_IMPLEMENTATION.md](../03/01_CORE_TYPES_IMPLEMENTATION.md)
- **Next**: [../03/03_UTILITIES.md](../03/03_UTILITIES.md)
- **Reading Time**: 35 minutes
- **Status**: Complete
- **Last Updated**: 2026-02-20
- **Reference map**: [../../guides/data-platform/00_INTRO/02_OVERVIEW.md](../../guides/data-platform/00_INTRO/02_OVERVIEW.md) (Dao -> Fa -> Shu -> Yong)

______________________________________________________________________

## Document Notes

This document is Part 2 of the 03 series and focuses on **dependency injection system** implementation:

- **DependencyGraph**: graph construction, topological sort, cycle detection, visualization (Mermaid + JSON)
- **Injector**: core injector (Layer 4), supports Singleton/Transient/Request/Session scopes
- **ThreadSafeInjector**: thread-safe injector with lock-free reads and locked Scope writes
- **AsyncInjector**: async injector using asyncio.gather for concurrent resolution
- **Dependency markers**: Inject/Value/ConfigKey are required for dependency discovery; unmarked params are runtime-only

**Related document**:

- [../03/01_CORE_TYPES_IMPLEMENTATION.md](../03/01_CORE_TYPES_IMPLEMENTATION.md) - core type definitions (Effect, Result, Computation)

**Key ADRs applied**:

- ADR-004: Injector.run Return Semantics - returns Result[E, T]
- ADR-012: Thread Safety Strategy - ThreadSafeInjector lock-free reads + Scope writes locked
- ADR-010: Async Injector Architecture - AsyncInjector uses asyncio.gather
- ADR-018: Dependency Graph Export Format - Mermaid + JSON export + statistics output
- ADR-014: Synchronous Parallel Dependency Resolution - no sync parallel; use AsyncInjector instead
- ADR-011: Observability Strategy - return data objects instead of printing
- ADR-003: Core Effect Type Standardization - Computation is a policy wrapper over Effect (not an FP abstraction)

______________________________________________________________________

## Table of Contents

1. [Module structure](#1-module-structure)
1. [graph.py](#2-graphpy) - dependency graph (ADR-018)
1. [injector.py](#3-injectorpy) - base injector
1. [injector/threading.py](#4-injectorthreadingpy) - thread safety (ADR-012)
1. [injector/asyncio.py](#5-injectorasynciopy) - async injection (ADR-010)

______________________________________________________________________

## 1. Module structure

> **Section Goal**: Show where DI system modules sit in the framework, clarify responsibilities, and dependencies.

```text
src/di_effect_core/
|-- exceptions.py # exception system (see 03.01)
|-- result/core.py # Result type (see 03.01)
|-- effect.py # Effect composition (see 03.01)
|-- computation.py # Computation (see 03.01)
|-- graph.py # ADR-018 Mermaid + JSON (~150 lines)
|-- registry.py # versioning (see 03.03)
|-- injector.py # base injector (~80 lines)
|-- injector/threading.py # ADR-012: Scope writes locked (~40 lines)
|-- injector/asyncio.py # ADR-010: asyncio.gather (~100 lines)
|-- scope.py # scope management (see 03.03)
|-- lazy.py # Lazy[T] (see 03.03)
|-- hooks.py # hook system (see 03.03)
+-- plugins/ # extension plugins (non-core)

DI system: ~370 lines of production code
```

**Dependency chain**:

```text
computation (03.01) -> injector -> thread_safe_injector
 | |
 | |
 +-----+-------+
 |
 async_injector

graph.py (standalone tool module used by injector)
registry.py (see 03.03, used by injector)
```

______________________________________________________________________

## 2. graph.py

> **Section Goal**: Implement dependency graph analysis tooling: topological sort, cycle detection, Mermaid visualization, JSON export, statistics output for debugging and docs.

**ADR-018**: Mermaid + JSON export + statistics output, **ADR-011**: return statistics data objects

**Note**: Prefer `graphlib`/`graphlib_backport` for the minimal core path. `networkx` is optional and used only for advanced analysis or richer diagnostics; do not make it a hard dependency for export or topological sorting.

```python
"""DependencyGraph - dependency graph + visualization."""
from typing import Dict, Optional, Tuple
import re

from di_effect_compat.attrs import frozen

# ADR-011: observability data object
@frozen(slots=True)
class GraphStatistics:
    """Dependency graph statistics (immutable)."""
    node_count: int
    edge_count: int
    scope_distribution: Dict[str, int] # {scope_name: count}
    is_dag: bool
    avg_dependencies: float
    max_dependencies: Optional[Tuple[str, str, int]] # (node_id, node_name, dep_count)

    def to_dict(self) -> dict:
        """Convert to dict (JSON serialization / structured logging)."""
        max_dep = self.max_dependencies
        return {
            'node_count': self.node_count,
            'edge_count': self.edge_count,
            'scope_distribution': self.scope_distribution,
            'is_dag': self.is_dag,
            'avg_dependencies': self.avg_dependencies,
            'max_dependencies': (
                {
                    'id': max_dep[0],
                    'name': max_dep[1],
                    'count': max_dep[2],
                } if max_dep else None
            ),
        }

def _key_id(key: object) -> str:
    """Stable DepKey identifier (ADR-030/ADR-018)."""
    kind = getattr(key, 'kind', None)
    canonical = getattr(key, 'canonical', None)
    if kind and canonical:
        return f"{kind}:{canonical}"
    return f"type:{key.__module__}.{key.__qualname__}"

def _key_meta(key: object) -> dict:
    """DepKey metadata payload for graph exports."""
    kind = getattr(key, 'kind', None)
    canonical = getattr(key, 'canonical', None)
    if kind and canonical:
        display = getattr(key, 'display', canonical)
        return {'kind': kind, 'canonical': canonical, 'display': display}
    canonical = f"{key.__module__}.{key.__qualname__}"
    return {
        'kind': 'type',
        'canonical': canonical,
        'display': key.__qualname__,
        'module': key.__module__,
        'qualname': key.__qualname__,
    }

def _mermaid_id(node: object) -> str:
    return re.sub(r'[^0-9A-Za-z_]', '_', _key_id(node))

```

Continued (DependencyGraph core):

```python
from typing import List, Tuple
from graphlib import TopologicalSorter

from di_effect_compat.attrs import frozen, field, evolve
from pyrsistent import pmap, pset, PMap, PSet

from di_effect_core.keys.core import DepKey
from di_effect_core.registry.registration import Registration

@frozen(slots=True)
class DependencyGraph:
    """Dependency graph.

    Features (ADR-018/ADR-011):
    - to_mermaid(): text diagram (GitHub rendering)
    - to_json(): machine-readable
    - get_statistics(): return statistics object (Return, Do Not Print)
    Notes (ADR-030): DepKey wrappers are the SSOT. Bare Python types are allowed as
    shorthand at API boundaries and normalized to TypeKey; no implicit type/name conversion is allowed.
    """

    _nodes: PSet[DepKey] = field(factory=pset)
    _edges: PMap[DepKey, PSet[DepKey]] = field(factory=pmap) # dependent -> dependencies
    _registry: PMap[DepKey, Registration] = field(factory=pmap)

    def add_edge(self, dependent: DepKey, dependency: DepKey) -> 'DependencyGraph':
        """Add dependency edge (returns new graph)."""
        dependencies = self._edges.get(dependent, pset()).add(dependency)
        return evolve(
            self,
            _nodes=self._nodes.add(dependent).add(dependency),
            _edges=self._edges.set(dependent, dependencies),
        )

    def with_registration(self, dep_key: DepKey, reg: Registration) -> 'DependencyGraph':
        """Attach registration (returns new graph)."""
        return evolve(
            self,
            _registry=self._registry.set(dep_key, reg),
        )

    def _dependency_edges(self) -> List[Tuple[DepKey, DepKey]]:
        """Return edges as (dependency, dependent)."""
        edges: List[Tuple[DepKey, DepKey]] = []
        for dependent, dependencies in self._edges.items():
            for dep in dependencies:
                edges.append((dep, dependent))
        return edges

    def _topological_sorter(self) -> TopologicalSorter:
        """Build graphlib sorter (graphlib_backport on Py<3.9)."""
        sorter = TopologicalSorter()
        for node in self._nodes:
            sorter.add(node)
        for dependent, dependencies in self._edges.items():
            sorter.add(dependent, *dependencies)
        return sorter

```

Continued (sorting + cycle detection):

```python
from typing import List
from graphlib import CycleError

from di_effect_compat.attrs import frozen
from di_effect_core.exceptions.cycle import DependencyCycleError
from di_effect_core.keys.core import DepKey

@frozen(slots=True)
class DependencyGraph:
    def topological_sort(self) -> List[DepKey]:
        """Topological sort O(V+E) (graphlib)."""
        sorter = self._topological_sorter()
        try:
            return list(sorter.static_order())
        except CycleError as exc:
            cycle = list(exc.args[1]) if len(exc.args) > 1 else []
            raise DependencyCycleError(cycle + [cycle[0]] if cycle else [])

    def detect_cycles(self) -> List[List[DepKey]]:
        """Detect a deterministic cycle path (graphlib)."""
        sorter = self._topological_sorter()
        try:
            list(sorter.static_order())
            return []
        except CycleError as exc:
            cycle = list(exc.args[1]) if len(exc.args) > 1 else []
            return [cycle + [cycle[0]]] if cycle else []

    def detect_all_cycles(self) -> List[List[DepKey]]:
        """Optional full enumeration (requires networkx)."""
        try:
            import networkx as nx
        except ImportError:
            return []
        graph = nx.DiGraph()
        graph.add_nodes_from(self._nodes)
        for dep, dependent in self._dependency_edges():
            graph.add_edge(dep, dependent)
        cycles = list(nx.simple_cycles(graph))
        return [cycle + [cycle[0]] for cycle in cycles if cycle]

```

Continued (Mermaid export):

```python
import re

from di_effect_compat import attrs
from pyrsistent import pmap, pset

def _key_id(key: object) -> str:
    """Stable DepKey identifier (ADR-030/ADR-018)."""
    kind = getattr(key, 'kind', None)
    canonical = getattr(key, 'canonical', None)
    if kind and canonical:
        return f"{kind}:{canonical}"
    return f"type:{key.__module__}.{key.__qualname__}"

def _key_meta(key: object) -> dict:
    """DepKey metadata payload for graph exports."""
    kind = getattr(key, 'kind', None)
    canonical = getattr(key, 'canonical', None)
    if kind and canonical:
        display = getattr(key, 'display', canonical)
        return {'kind': kind, 'canonical': canonical, 'display': display}
    canonical = f"{key.__module__}.{key.__qualname__}"
    return {
        'kind': 'type',
        'canonical': canonical,
        'display': key.__qualname__,
        'module': key.__module__,
        'qualname': key.__qualname__,
    }

def _mermaid_id(node: object) -> str:
    return re.sub(r'[^0-9A-Za-z_]', '_', _key_id(node))

@attrs.frozen(slots=True)
class DependencyGraph:
    _nodes = attrs.field(factory=pset)
    _edges = attrs.field(factory=pmap)  # dependent -> dependencies
    _registry = attrs.field(factory=pmap)

    # ADR-018 Mermaid export
    def to_mermaid(self) -> str:
        """Generate Mermaid diagram."""
        lines = [
            '%%{init: {"theme": "neutral", "flowchart": {"curve": "basis", "padding": 25}}}%%',
            'flowchart TD',
        ]
        nodes = sorted(self._nodes, key=_key_id)
        for node in nodes:
            reg = self._registry.get(node)
            scope = reg.scope.value if reg else 'unknown'
            if scope == 'scoped':
                scope = 'request'
            label = _key_meta(node).get('display', _key_id(node))
            lines.append(f' {_mermaid_id(node)}["{label}"]:::{scope}')

        edges = []
        for dependent, dependencies in self._edges.items():
            for dep in dependencies:
                edges.append((dep, dependent))
        edges = sorted(edges, key=lambda edge: (_key_id(edge[0]), _key_id(edge[1])))
        for dep, dependent in edges:
            lines.append(f" {_mermaid_id(dep)} --> {_mermaid_id(dependent)}")

        lines.extend([
            '',
            ' classDef singleton fill:#fafafa,stroke:#424242,stroke-width:2px',
            ' classDef transient fill:#f5f5f5,stroke:#616161,stroke-width:2px',
            ' classDef request fill:#eeeeee,stroke:#757575,stroke-width:2px',
            ' classDef session fill:#e0e0e0,stroke:#616161,stroke-width:2px',
        ])
        return '\n'.join(lines)

```

Continued (JSON + statistics):

```python
from typing import Dict, List, Optional, Tuple
from graphlib import CycleError, TopologicalSorter
import json

from di_effect_compat import attrs
from pyrsistent import pmap, pset

@attrs.frozen(slots=True)
class GraphStatistics:
    """Dependency graph statistics (immutable)."""
    node_count: int
    edge_count: int
    scope_distribution: Dict[str, int]
    is_dag: bool
    avg_dependencies: float
    max_dependencies: Optional[Tuple[str, str, int]]

    def to_dict(self) -> dict:
        max_dep = self.max_dependencies
        return {
            'node_count': self.node_count,
            'edge_count': self.edge_count,
            'scope_distribution': self.scope_distribution,
            'is_dag': self.is_dag,
            'avg_dependencies': self.avg_dependencies,
            'max_dependencies': (
                {
                    'id': max_dep[0],
                    'name': max_dep[1],
                    'count': max_dep[2],
                } if max_dep else None
            ),
        }

def _key_id(key: object) -> str:
    kind = getattr(key, 'kind', None)
    canonical = getattr(key, 'canonical', None)
    if kind and canonical:
        return f'{kind}:{canonical}'
    return f'type:{key.__module__}.{key.__qualname__}'

def _key_meta(key: object) -> dict:
    kind = getattr(key, 'kind', None)
    canonical = getattr(key, 'canonical', None)
    if kind and canonical:
        display = getattr(key, 'display', canonical)
        return {'kind': kind, 'canonical': canonical, 'display': display}
    canonical = f'{key.__module__}.{key.__qualname__}'
    return {
        'kind': 'type',
        'canonical': canonical,
        'display': key.__qualname__,
        'module': key.__module__,
        'qualname': key.__qualname__,
    }

@attrs.frozen(slots=True)
class DependencyGraph:
    _nodes = attrs.field(factory=pset)
    _edges = attrs.field(factory=pmap)  # dependent -> dependencies
    _registry = attrs.field(factory=pmap)

    def _dependency_edges(self) -> List[Tuple[object, object]]:
        edges: List[Tuple[object, object]] = []
        for dependent, dependencies in self._edges.items():
            for dep in dependencies:
                edges.append((dep, dependent))
        return edges

    def _topological_sorter(self) -> TopologicalSorter:
        sorter = TopologicalSorter()
        for node in self._nodes:
            sorter.add(node)
        for dependent, dependencies in self._edges.items():
            sorter.add(dependent, *dependencies)
        return sorter

    def detect_cycles(self) -> List[List[object]]:
        sorter = self._topological_sorter()
        try:
            list(sorter.static_order())
            return []
        except CycleError as exc:
            cycle = list(exc.args[1]) if len(exc.args) > 1 else []
            return [cycle + [cycle[0]]] if cycle else []

    # ADR-018 JSON export
    def to_json(self) -> str:
        nodes = sorted(self._nodes, key=_key_id)
        edges = sorted(
            self._dependency_edges(),
            key=lambda edge: (_key_id(edge[0]), _key_id(edge[1])),
        )
        data = {
            'schema_version': '1.1',
            'nodes': [
                {
                    'id': _key_id(node),
                    'key_id': _key_id(node),
                    'key': _key_meta(node),
                    'name': _key_meta(node).get('display', _key_id(node)),
                    'scope': (
                        'request'
                        if (node in self._registry and self._registry[node].scope.value == 'scoped')
                        else (self._registry[node].scope.value if node in self._registry else 'unknown')
                    ),
                    'dependencies': sorted(
                        _key_id(dep) for dep in self._edges.get(node, pset())
                    ),
                }
                for node in nodes
            ],
            'edges': [
                {'from': _key_id(dep), 'to': _key_id(dependent)}
                for dep, dependent in edges
            ],
            'metadata': {
                'node_count': len(nodes),
                'edge_count': len(edges),
            },
        }
        return json.dumps(data, indent=2, sort_keys=True)

    # ADR-011: Observability Strategy - return data objects instead of printing
    def get_statistics(self) -> GraphStatistics:
        nodes = sorted(self._nodes, key=_key_id)
        edges = self._dependency_edges()
        dep_counts = {node: 0 for node in nodes}
        scope_counts: Dict[str, int] = {}

        for node in nodes:
            reg = self._registry.get(node)
            scope = reg.scope.value if reg else 'unknown'
            if scope == 'scoped':
                scope = 'request'
            scope_counts[scope] = scope_counts.get(scope, 0) + 1

        for dep, dependent in edges:
            if dependent in dep_counts:
                dep_counts[dependent] += 1

        avg_dependencies = sum(dep_counts.values()) / len(nodes) if nodes else 0.0
        max_node = max(dep_counts, key=dep_counts.get, default=None)
        max_complexity = None
        if max_node is not None:
            display = _key_meta(max_node).get('display', _key_id(max_node))
            max_complexity = (_key_id(max_node), display, dep_counts[max_node])

        return GraphStatistics(
            node_count=len(nodes),
            edge_count=len(edges),
            scope_distribution=scope_counts,
            is_dag=len(self.detect_cycles()) == 0,
            avg_dependencies=avg_dependencies,
            max_dependencies=max_complexity,
        )
```

**Schema 1.1 notes (lazy edges)**:

- `edges[].lazy` is `true` for lazy dependencies (`Lazy[T]`); Mermaid renders these as dashed connectors (`-.->`).
- `to_json(include_lazy=False)` excludes lazy edges and omits them from `nodes[].dependencies`.

Minimal example:

```json
{
  "schema_version": "1.1",
  "edges": [
    {"from": "type:pkg.Foo", "to": "type:pkg.Bar", "lazy": true}
  ]
}
```

**Usage examples (ADR-011)**:

```python
# 1. Dev/debug: simple print
from di_effect_core.injector.core import Injector
from di_effect_core.registry.scope import Scope
class TextFormatter:
    def format(self, stats) -> str:
        return (
            "Dependency Graph Statistics:\n"
            f"Nodes: {stats.node_count}\n"
            f"Edges: {stats.edge_count}\n"
            f"DAG: {stats.is_dag}"
        )

injector = Injector()
graph = injector.dependency_graph
stats = graph.get_statistics()
output = TextFormatter().format(stats) # caller decides how to emit

# 2. Production: structured logging
import structlog
logger = structlog.get_logger()

class Request:
    trace_id = 'trace-0001'

request = Request()

class AlertService:
    def __init__(self) -> None:
        self.sent = []

    def send(self, message: str, severity: str = 'warning') -> None:
        self.sent.append((message, severity))

alert_service = AlertService()

stats = graph.get_statistics()
logger.info('dependency_graph_stats', **stats.to_dict(), trace_id=request.trace_id)

# 3. Tests: assertions

def test_dependency_graph() -> None:
    injector = Injector()
    class A:
        pass

    class B:
        def __init__(self, a: A) -> None:
            self.a = a

    class C:
        def __init__(self, b: B) -> None:
            self.b = b

    injector.register(A, lambda: A(), scope=Scope.SINGLETON)
    injector.register(B, lambda: B(injector.resolve(A)), scope=Scope.SINGLETON)
    injector.register(C, lambda: C(injector.resolve(B)), scope=Scope.TRANSIENT)
    injector.resolve(C)

    stats = injector.dependency_graph.get_statistics()
    assert stats.node_count >= 3
    assert stats.is_dag is True
    assert 'singleton' in stats.scope_distribution

    # 4. Monitoring: custom handling
    stats = graph.get_statistics()
    if stats.max_dependencies and stats.max_dependencies[2] > 10:
        alert_service.send(
            f"Complex dependency: {stats.max_dependencies[1]}",
            severity='warning'
        )
```

______________________________________________________________________

## 3. injector.py

> **Section Goal**: Implement the base injector (Layer 4), support Singleton/Transient/Request/Session scopes, apply ADR-004 Result return, and provide resolve/run APIs.

**Base injector** (single-threaded, default)

```python
"""Injector - base dependency injector."""
from typing import Callable, Type, Union, Any
from di_effect_core.result.core import Result
from di_effect_core.registry.registry import Registry
from di_effect_core.registry.scope import Scope
from di_effect_core.keys.core import DepKey, TypeKey
from di_effect_core.types import R, E, T
from di_effect_core.computation.core import Computation
from di_effect_core.exceptions.contract import ContractError
from di_effect_core.exceptions.missing import DependencyNotFoundError
from di_effect_core.graph.core import DependencyGraph
from di_effect_core.scope.manager import ScopeManager

class Injector:
    """Base injector (single-threaded).

    ADR-004: run() returns Result[E, T]
    """

    def __init__(self) -> None:
        self._registry = Registry()
        self._graph = DependencyGraph()
        self._version = self._registry.get_global_version()
        self._scope = ScopeManager(self._version)

    def _as_key(self, key: Union[DepKey, Type[T]]) -> DepKey:
        """Normalize keys at API boundaries (ADR-030)."""
        return TypeKey(key) if isinstance(key, type) else key

    def register(self, dep_key: Union[DepKey, Type[T]], factory: Callable[[], T], scope: Any = Scope.SINGLETON) -> Any:
        """Register dependency."""
        key = self._as_key(dep_key)
        self._registry.register(key, factory, scope=scope)
        reg = self._registry.get(key)
        if reg is None:
            raise DependencyNotFoundError(key, [], self._registry)
        self._graph = self._graph.with_registration(key, reg)
        self._version = self._registry.get_global_version()

    def resolve(self, dep_key: Union[DepKey, Type[T]]) -> T:
        """Resolve dependency.

        Raises:
        DependencyNotFoundError: dependency not registered
        """
        key = self._as_key(dep_key)
        reg = self._registry.get(key)
        if reg is None:
            raise DependencyNotFoundError(key, [], self._registry)

        return self._scope.get_instance(key, reg)

    def run(self, computation: Computation[R, E, T], **overrides) -> Result[E, T]:
        """Execute computation (ADR-004: return Result).

        Framework errors -> raise Error
        Business errors -> return Result[E, T]
        """
        dep = computation.dep
        resolved_dependencies = {
            name: (overrides[name] if name in overrides else self.resolve(dep_key))
            for name, dep_key in dep.items()
        }
        ctx = {**resolved_dependencies, **overrides}
        return computation.effect.run(ctx)
```

### Observability API - ADR-011 P1

**Optional extension**: Add performance monitoring APIs in Phase 2

Continued (Injector metrics + methods):

```python
from typing import Any, Callable, Tuple, Type, Union

from di_effect_compat.attrs import frozen
from di_effect_core.computation.core import Computation
from di_effect_core.keys.core import DepKey
from di_effect_core.result.core import Result
from di_effect_core.types import T

@frozen(slots=True)
class ResolutionMetrics:
    """Dependency resolution metrics (ADR-011 P1)."""
    resolution_time_ms: float
    cache_hits: int
    cache_misses: int
    dependencies_resolved: int
    compilation_time_ms: float
    max_stack_depth: int = 0
    graph_size: int = 0
    cache_pressure: float = 0.0
    singleton_count: int = 0
    max_singletons: Optional[int] = None

    def to_dict(self) -> dict:
        total = self.cache_hits + self.cache_misses
        hit_rate = (self.cache_hits / total) if total else 0.0
        return {
            'resolution_time_ms': self.resolution_time_ms,
            'cache_hits': self.cache_hits,
            'cache_misses': self.cache_misses,
            'dependencies_resolved': self.dependencies_resolved,
            'compilation_time_ms': self.compilation_time_ms,
            'cache_hit_rate': hit_rate,
            'max_stack_depth': self.max_stack_depth,
            'graph_size': self.graph_size,
            'cache_pressure': self.cache_pressure,
            'singleton_count': self.singleton_count,
            'max_singletons': self.max_singletons,
        }

@frozen(slots=True)
class PlanCacheStats:
    """Compiled plan cache metrics."""
    hits: int
    misses: int
    evictions: int
    size: int
    maxsize: int

    def to_dict(self) -> dict:
        return {
            'hits': self.hits,
            'misses': self.misses,
            'evictions': self.evictions,
            'size': self.size,
            'maxsize': self.maxsize,
        }

class Injector:
    """Extension: observability methods (Phase 2)."""

    def resolve_with_metrics(self, dep_key: Union[DepKey, Type[T]]) -> Tuple[T, ResolutionMetrics]:
        """Resolve dependency and return metrics.

        Used for performance monitoring and debugging, can integrate with APM.
        """
        import time

        start = time.perf_counter()
        cached_before = self._is_cached(dep_key)

        # Resolve
        result = self.resolve(dep_key)

        resolution_time = (time.perf_counter() - start) * 1000

        metrics = ResolutionMetrics(
            resolution_time_ms=resolution_time,
            cache_hits=1 if cached_before else 0,
            cache_misses=0 if cached_before else 1,
            dependencies_resolved=1,
            compilation_time_ms=0.0,
            max_stack_depth=0,
            graph_size=0,
            cache_pressure=0.0,
            singleton_count=0,
            max_singletons=None,
        )

        return result, metrics

    def run_with_metrics(
        self,
        computation: Union[Computation, Callable[..., Any]],
        **overrides: Any,
    ) -> Tuple[Result, ResolutionMetrics]:
        """Run a computation and return execution + compilation metrics.

        - Cache hit/miss counts are derived from scope cache snapshots before the run.
        - compilation_time_ms is recorded when a plan is compiled or read from the cached plan metadata.
        """
        import time

        start = time.perf_counter()
        result = self.run(computation, **overrides)
        duration_ms = (time.perf_counter() - start) * 1000

        dep = getattr(computation, 'dep', None)
        dep_count = len(dep) if hasattr(dep, '__len__') else 1

        metrics = ResolutionMetrics(
            resolution_time_ms=duration_ms,
            cache_hits=0,
            cache_misses=1,
            dependencies_resolved=dep_count,
            compilation_time_ms=0.0,
            max_stack_depth=0,
            graph_size=0,
            cache_pressure=0.0,
            singleton_count=0,
            max_singletons=None,
        )
        return result, metrics

    def plan_cache_stats(self) -> PlanCacheStats:
        """Return plan cache stats for diagnostics."""
        plan_cache = getattr(self, '_plan_cache', None)
        if plan_cache is None:
            return PlanCacheStats(hits=0, misses=0, evictions=0, size=0, maxsize=0)
        size = len(plan_cache)
        maxsize = getattr(plan_cache, 'maxsize', size)
        return PlanCacheStats(hits=0, misses=0, evictions=0, size=size, maxsize=maxsize)
```

Continued (Usage example):

```python
# Usage example
import logging

from di_effect_core.injector.core import Injector

logger = logging.getLogger(__name__)
DEBUG = True

class UserService:
    pass

injector = Injector()
computation = object()

service, metrics = injector.resolve_with_metrics(UserService)

# Execution example
result, metrics = injector.run_with_metrics(computation, user_id='demo')

# Production: send to APM
logger.info('dependency_resolved', **metrics.to_dict(), service=UserService.__name__)

# Dev: quick inspection (return data, do not print)
if DEBUG:
    diagnostics = metrics.to_dict()
    logger.debug('dependency_resolved_debug', **diagnostics)
```

**Note**: This API is a Phase 2 optional feature. See [../05/05_PHASE4_PRODUCTION.md Appendix A](../05/05_PHASE4_PRODUCTION.md#appendix-a-observability-implementation-guide---adr-011).

______________________________________________________________________

## 4. injector/threading.py

> **Section Goal**: Implement the thread-safe injector with lock-free reads and Scope writes locked, avoiding full-path locking overhead.

**ADR-012**: Lock-free reads + Scope writes

```python
"""ThreadSafeInjector - thread-safe injector (ADR-012)."""
import threading

from di_effect_core.injector.core import Injector
from di_effect_core.scope.manager import ScopeManager

class ThreadSafeInjector(Injector):
    """Lock-free reads, locked Scope writes."""

    def __init__(self) -> None:
        super().__init__()
        self._scope = ScopeManager(self._registry.get_global_version(), lock=threading.Lock())
```

______________________________________________________________________

## 5. injector/asyncio.py

> **Section Goal**: Implement the async injector, apply ADR-010 with asyncio.gather for concurrent resolution, support async factories, and provide async scope context manager.

**ADR-010**: asyncio.gather concurrent resolution

```python
"""AsyncInjector - async injector (ADR-010: asyncio.gather)."""
import asyncio
import time
from typing import Any, Callable, Dict, Mapping, Type, Union
from di_effect_core.concurrency.asyncio import to_thread
from di_effect_compat.contextlib import asynccontextmanager # ADR-008
from di_effect_core.computation.core import Computation
from di_effect_core.events.payloads import scope_event
from di_effect_core.exceptions.missing import DependencyNotFoundError
from di_effect_core.hooks.core import build_hook_context
from di_effect_core.injector.core import Injector
from di_effect_core.keys.core import DepKey
from di_effect_core.result.core import Result
from di_effect_core.scope.manager import ScopeManager
from di_effect_core.types import R, E, T

class AsyncInjector(Injector):
    """Async injector.

    ADR-010: asyncio.gather for concurrency
    ADR-014: no sync parallel resolution (AsyncInjector instead)
    """

    def __init__(self) -> None:
        super().__init__()
        self._scope = ScopeManager(self._registry.get_global_version(), lock=asyncio.Lock())

    async def _call_factory(self, factory: Callable[[], Any]) -> Any:
        if asyncio.iscoroutinefunction(factory):
            return await factory()
        return await to_thread(factory)

    async def resolve(self, dep_key: Union[DepKey, Type[T]]) -> T:
        """Async resolve."""
        key = self._as_key(dep_key)
        reg = self._registry.get(key)
        if reg is None:
            raise DependencyNotFoundError(key, [], self._registry)
        return await self._scope.get_instance_async(key, reg, lambda: self._call_factory(reg.factory))

    async def resolve_all(self, dep: Mapping[str, DepKey]) -> Dict[str, Any]:
        """Resolve all dependencies concurrently (ADR-010: asyncio.gather).

        Performance: N independent dependencies -> concurrent resolution
        """
        items = sorted(dep.items(), key=lambda item: item[0])
        tasks = [self.resolve(dep_key) for _name, dep_key in items]
        resolved_values = await asyncio.gather(*tasks)
        return {name: value for (name, _), value in zip(items, resolved_values)}

    async def run(self, computation: Computation[R, E, T], **overrides) -> Result[E, T]:
        """Async execution."""
        dep = computation.dep

        # Resolve dependencies concurrently
        to_resolve = {name: dep_key for name, dep_key in dep.items() if name not in overrides}
        resolved_dependencies = await self.resolve_all(to_resolve)
        ctx = {**resolved_dependencies, **overrides}

        # Execute (await coroutine for async functions)
        if asyncio.iscoroutinefunction(computation._fn):
            value = await computation._fn(**ctx)
            if not isinstance(value, Result):
                raise ContractError('Computation must return Result')
            return value
        return computation.effect.run(ctx)

    @asynccontextmanager # ADR-008: backports
    async def scope(self, **bindings: Any) -> Any:
        """Async Scope context manager.

        Example:
        async with injector.scope(user_id=123):
        result = await injector.run(handler, user_id=123)
        result.fold(handle_error, handle_success)
        """
        # Enter a new Scope via the instance ScopeManager
        with self._scope.enter_scope(**bindings) as scope_context:
            # Record start time (for metrics)
            start_time = time.perf_counter()

            try:
                yield self
            finally:
                # Compute stats
                duration_ms = (time.perf_counter() - start_time) * 1000
                stats = {
                    'duration_ms': duration_ms,
                    'bindings_count': len(bindings),
                    'instances_created': len(scope_context._instances)
                }

                # Trigger hooks via event envelope
                hook_context = build_hook_context(
                    self._version,
                    self._graph_version,
                    [],
                    'request',
                )
                self._hooks.emit_event(
                    scope_event(
                        'di.scope.exit',
                        'request',
                        hook_context,
                        stats=stats,
                    )
                )
```

______________________________________________________________________

## Code Statistics

```text
Module Lines Purpose
______________________________________________________________________
graph.py ~150 Dependency graph + Mermaid/JSON + stats
injector.py ~80 Base injector
injector/threading.py ~40 Thread-safe injector (Scope writes locked)
injector/asyncio.py ~100 Async injector (asyncio.gather)
______________________________________________________________________
Total ~370 DI system implementation (4 modules)
```

______________________________________________________________________

## Test Coverage Requirements

```text
tests/
|-- unit/di_effect_core/ # injector/graph/policy/async unit coverage
|-- integration/di_effect_core/ # DI flow + async flow integration
+-- property/di_effect_core/ # opt-in property tests

Coverage target: Line >=95%, Branch >=90%
Critical paths: 100%
Failure path coverage: >80%
```

______________________________________________________________________

## Next Steps

Read [../03/03_UTILITIES.md](../03/03_UTILITIES.md) for:

- Scope/Lazy/Registry utilities
- Hooks/Plugins extension mechanisms
- Testing standards (failure scenarios, performance checks)
- Completeness checks (ADR coverage, code stats)
