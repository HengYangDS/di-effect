"""Dependency graph with visualization and statistics."""

# ============================================================================
# Imports
# ============================================================================

import json
import re
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Tuple

from graphlib import CycleError
from graphlib import TopologicalSorter
from pyrsistent import pmap
from pyrsistent import pset
from pyrsistent.typing import PMap
from pyrsistent.typing import PSet

from di_effect_compat import attrs
from di_effect_core.constants import DEFAULT_ENCODING
from di_effect_core.exceptions import DependencyCycleError
from di_effect_core.exceptions import DependencyError
from di_effect_core.keys import DepKey
from di_effect_core.keys import key_display
from di_effect_core.keys import key_id
from di_effect_core.keys import key_metadata
from di_effect_core.optional import optional
from di_effect_core.optional import optional_available
from di_effect_core.registry import Registration

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'DependencyGraph',
    'DependencyEdge',
    'GraphStatistics',
]

# ============================================================================
# Types and Constants
# ============================================================================

_ORJSON = optional('orjson')
_NETWORKX = optional('networkx')
_CYCLE_ARGS_MIN = 2
_CYCLE_ARGS_INDEX = 1

# ============================================================================
# Public API
# ============================================================================


@attrs.frozen
class GraphStatistics:
    """Dependency graph statistics data object."""

    node_count: int
    edge_count: int
    scope_distribution: Dict[str, int]
    is_dag: bool
    avg_dependencies: float
    max_dependencies: Optional[Tuple[str, str, int]]

    def to_dict(self) -> dict:
        return {
            'node_count': self.node_count,
            'edge_count': self.edge_count,
            'scope_distribution': self.scope_distribution,
            'is_dag': self.is_dag,
            'avg_dependencies': self.avg_dependencies,
            'max_dependencies': {
                'id': self.max_dependencies[0],
                'name': self.max_dependencies[1],
                'count': self.max_dependencies[2],
            }
            if self.max_dependencies
            else None,
        }


@attrs.frozen
class DependencyEdge:
    dependency: DepKey
    lazy: bool = False


@attrs.frozen
class DependencyGraph:
    """Dependency graph with exports and statistics."""

    _nodes: PSet[DepKey] = attrs.field(factory=pset, alias='_nodes')
    _edges: PMap[DepKey, PSet[DependencyEdge]] = attrs.field(factory=pmap, alias='_edges')
    _registry: PMap[DepKey, Registration] = attrs.field(factory=pmap, alias='_registry')
    _version: int = attrs.field(default=0, alias='_version')

    def add_edge(
        self,
        dependent: DepKey,
        dependency: DepKey,
        *,
        lazy: bool = False,
    ) -> 'DependencyGraph':
        current = self._edges.get(dependent, pset())
        edge = DependencyEdge(dependency=dependency, lazy=lazy)
        if edge in current:
            return self
        dependencies = current.add(edge)
        return attrs.evolve(
            self,
            _nodes=self._nodes.add(dependent).add(dependency),
            _edges=self._edges.set(dependent, dependencies),
            _version=self._version + 1,
        )

    def with_registration(self, dep_key: DepKey, reg: Registration) -> 'DependencyGraph':
        current = self._registry.get(dep_key)
        if current == reg:
            return self
        return attrs.evolve(
            self,
            _registry=self._registry.set(dep_key, reg),
            _version=self._version + 1,
        )

    def get_version(self) -> int:
        return self._version

    def _dependency_edges(
        self, *, include_lazy: bool = True
    ) -> Iterable[Tuple[DepKey, DepKey, bool]]:
        for dependent, dependencies in self._edges.items():
            for edge in dependencies:
                if not include_lazy and edge.lazy:
                    continue
                yield (edge.dependency, dependent, edge.lazy)

    def edge_counts(self) -> dict:
        total = 0
        lazy = 0
        for _dep, _dependent, is_lazy in self._dependency_edges(include_lazy=True):
            total += 1
            if is_lazy:
                lazy += 1
        return {
            'total': total,
            'strong': total - lazy,
            'lazy': lazy,
        }

    def _strong_dependencies(self) -> Dict[DepKey, List[DepKey]]:
        deps: Dict[DepKey, List[DepKey]] = {node: [] for node in self._nodes}
        for dependent, dependencies in self._edges.items():
            strong = [edge.dependency for edge in dependencies if not edge.lazy]
            deps.setdefault(dependent, []).extend(strong)
        for key, values in deps.items():
            deps[key] = sorted(values, key=key_id)
        return deps

    def topological_sort(self) -> List[DepKey]:
        sorter = TopologicalSorter()
        dependencies = self._strong_dependencies()
        for node in sorted(dependencies.keys(), key=key_id):
            sorter.add(node, *dependencies[node])
        try:
            return list(sorter.static_order())
        except CycleError as exc:
            cycle = _cycle_from_exception(exc)
            if not cycle:
                cycles = self.detect_cycles()
                cycle = cycles[0] if cycles else []
            raise DependencyCycleError(cycle) from exc

    def detect_cycles(self) -> List[List[DepKey]]:
        sorter = TopologicalSorter()
        dependencies = self._strong_dependencies()
        for node in sorted(dependencies.keys(), key=key_id):
            sorter.add(node, *dependencies[node])
        try:
            list(sorter.static_order())
            return []
        except CycleError as exc:
            cycle = _cycle_from_exception(exc)
            return [cycle] if cycle else []

    def detect_cycles_full(self) -> List[List[DepKey]]:
        """Detect all cycles using optional networkx (falls back to single-cycle detection)."""
        if not optional_available(_NETWORKX):
            return self.detect_cycles()
        try:
            nx = _NETWORKX.require('DependencyGraph.detect_cycles_full')
            graph = nx.DiGraph()
            for node in self._nodes:
                graph.add_node(node)
            for dep, dependent, _lazy in self._dependency_edges(include_lazy=False):
                graph.add_edge(dep, dependent)
            cycles = list(nx.simple_cycles(graph))
        except (AttributeError, DependencyError, RuntimeError, TypeError, ValueError):
            return self.detect_cycles()
        return _normalize_cycles(cycles)

    def to_mermaid(self, *, include_lazy: bool = True) -> str:
        lines = [
            '%%{init: {"theme": "neutral", "flowchart": {"curve": "basis", "padding": 25}}}%%',
            'flowchart TD',
        ]
        nodes = sorted(self._nodes, key=_node_id)

        for node in nodes:
            reg = self._registry.get(node)
            scope = _normalize_scope_name(reg.scope.value if reg else 'unknown')
            lines.append(f'    {_mermaid_id(node)}["{_node_name(node)}"]:::{scope}')

        edges = sorted(
            self._dependency_edges(include_lazy=include_lazy),
            key=lambda edge: (_node_id(edge[0]), _node_id(edge[1])),
        )
        for dep, dependent, lazy in edges:
            connector = '-.->' if lazy else '-->'
            lines.append(f'    {_mermaid_id(dep)} {connector} {_mermaid_id(dependent)}')

        lines.extend(
            [
                '',
                '    classDef singleton fill:#fafafa,stroke:#424242,stroke-width:2px',
                '    classDef transient fill:#f5f5f5,stroke:#616161,stroke-width:2px',
                '    classDef request fill:#eeeeee,stroke:#757575,stroke-width:2px',
                '    classDef session fill:#e0e0e0,stroke:#616161,stroke-width:2px',
            ]
        )
        return '\n'.join(lines)

    def to_json(self, *, include_lazy: bool = True) -> str:
        nodes = sorted(self._nodes, key=_node_id)
        edges = sorted(
            self._dependency_edges(include_lazy=include_lazy),
            key=lambda edge: (_node_id(edge[0]), _node_id(edge[1])),
        )

        data = {
            'schema_version': '1.1',
            'nodes': [
                {
                    'id': _node_id(node),
                    'key_id': _node_id(node),
                    'key': key_metadata(node),
                    'name': _node_name(node),
                    'scope': _normalize_scope_name(
                        self._registry[node].scope.value if node in self._registry else 'unknown'
                    ),
                    'dependencies': sorted(
                        _node_id(edge.dependency)
                        for edge in self._edges.get(node, pset())
                        if include_lazy or not edge.lazy
                    ),
                }
                for node in nodes
            ],
            'edges': [
                {'from': _node_id(dep), 'to': _node_id(dependent), 'lazy': lazy}
                for dep, dependent, lazy in edges
            ],
            'metadata': {
                'node_count': len(nodes),
                'edge_count': len(edges),
            },
        }
        return _dump_json(data)

    def get_statistics(self) -> GraphStatistics:
        nodes = sorted(self._nodes, key=_node_id)
        edges = list(self._dependency_edges())
        dep_counts = dict.fromkeys(nodes, 0)
        scope_counts: Dict[str, int] = {}

        for node in nodes:
            reg = self._registry.get(node)
            scope = _normalize_scope_name(reg.scope.value if reg else 'unknown')
            scope_counts[scope] = scope_counts.get(scope, 0) + 1

        for _, dependent, _ in edges:
            if dependent in dep_counts:
                dep_counts[dependent] += 1

        avg_dependencies = sum(dep_counts.values()) / len(nodes) if nodes else 0.0
        max_node = max(dep_counts, key=lambda item: dep_counts.get(item, 0), default=None)
        max_complexity = None
        if max_node is not None:
            max_complexity = (_node_id(max_node), _node_name(max_node), dep_counts[max_node])

        return GraphStatistics(
            node_count=len(nodes),
            edge_count=len(edges),
            scope_distribution=scope_counts,
            is_dag=len(self.detect_cycles()) == 0,
            avg_dependencies=avg_dependencies,
            max_dependencies=max_complexity,
        )


# ============================================================================
# Private Helpers
# ============================================================================


def _node_id(node: DepKey) -> str:
    return key_id(node)


def _node_name(node: DepKey) -> str:
    return key_metadata(node).get('display', key_display(node))


def _mermaid_id(node: DepKey) -> str:
    return re.sub(r'[^0-9A-Za-z_]', '_', key_id(node))


def _normalize_scope_name(scope_name: str) -> str:
    if scope_name in ('scoped', 'request'):
        return 'request'
    return scope_name


def _cycle_from_exception(exc: CycleError) -> List[DepKey]:
    if len(exc.args) >= _CYCLE_ARGS_MIN and isinstance(exc.args[_CYCLE_ARGS_INDEX], list):
        return exc.args[_CYCLE_ARGS_INDEX]
    return []


def _dump_json(data: dict) -> str:
    if not optional_available(_ORJSON):
        return json.dumps(data, indent=2, sort_keys=True)
    orjson = _ORJSON.require('DependencyGraph.to_json')
    return orjson.dumps(
        data,
        option=orjson.OPT_INDENT_2 | orjson.OPT_SORT_KEYS,
    ).decode(DEFAULT_ENCODING)


def _normalize_cycles(cycles: Iterable[Iterable[DepKey]]) -> List[List[DepKey]]:
    normalized = []
    for cycle in cycles:
        items = list(cycle)
        if not items:
            continue
        normalized.append(_rotate_cycle(items))
    normalized.sort(key=_cycle_sort_key)
    return normalized


def _rotate_cycle(nodes: List[DepKey]) -> List[DepKey]:
    ids = [key_id(node) for node in nodes]
    min_id = min(ids)
    start = ids.index(min_id)
    return nodes[start:] + nodes[:start]


def _cycle_sort_key(nodes: List[DepKey]) -> Tuple[str, ...]:
    return tuple(key_id(node) for node in nodes)
