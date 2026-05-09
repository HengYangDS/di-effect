"""Dependency graph utilities for analysis.

Responsibility: Build and analyze dependency graphs so outputs stay consistent.
Usage: Use for diagnostics and visualization.
Boundary: No resolution or execution.
"""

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
from typing import cast

import di_effect_compat.runtime.attrs as attrs
from di_effect_compat.runtime.map_backend import MapBackend
from di_effect_compat.runtime.map_backend import map_backend
from di_effect_compat.stdlib.graphlib import CycleError
from di_effect_compat.stdlib.graphlib import TopologicalSorter
from di_effect_core.collections.pset import PSet
from di_effect_core.collections.pset import pset
from di_effect_core.constants import DEFAULT_ENCODING
from di_effect_core.constants import MAX_DEPENDENCY_GRAPH_SIZE
from di_effect_core.exceptions.resolution.cycle import DependencyCycleError
from di_effect_core.exceptions.resolution.optional import DependencyError
from di_effect_core.graph.edge import DependencyEdge
from di_effect_core.graph.kernel.graph import GraphKernel
from di_effect_core.graph.kernel.models import GraphEdge
from di_effect_core.graph.kernel.models import GraphNode
from di_effect_core.graph.stats import GraphStatistics
from di_effect_core.keys.core import DepKey
from di_effect_core.keys.description import key_metadata
from di_effect_core.keys.identity import key_display
from di_effect_core.keys.identity import key_id
from di_effect_core.optional.core import optional_available
from di_effect_core.optional.probes import core_optional_dependency
from di_effect_core.optional.registry import DEPENDENCY_NETWORKX
from di_effect_core.optional.registry import DEPENDENCY_ORJSON
from di_effect_core.registry.registration import Registration

# ============================================================================
# Types and Constants
# ============================================================================

_ORJSON = core_optional_dependency(DEPENDENCY_ORJSON)
_NETWORKX = core_optional_dependency(DEPENDENCY_NETWORKX)
_NETWORKX_EXCEPTIONS = (
    AttributeError,
    DependencyError,
    RuntimeError,
    TypeError,
    ValueError,
)
_DEPENDENCY_EDGE_KIND = 'depends_before'
_DEPENDENCY_NODE_KIND = 'dependency'
_CYCLE_ARGS_MIN = 2
_CYCLE_ARGS_INDEX = 1

# ============================================================================
# Public API
# ============================================================================


@attrs.frozen
class DependencyGraph:
    """Dependency graph with exports and statistics."""

    _nodes: PSet[DepKey] = attrs.field(factory=pset, alias='_nodes')
    _edges: MapBackend[DepKey, PSet[DependencyEdge]] = attrs.field(
        factory=map_backend, alias='_edges'
    )
    _registry: MapBackend[DepKey, Registration] = attrs.field(
        factory=map_backend, alias='_registry'
    )
    _version: int = attrs.field(default=0, alias='_version')
    _max_size: Optional[int] = attrs.field(
        default=MAX_DEPENDENCY_GRAPH_SIZE,
        alias='_max_size',
    )

    def add_edge(
        self,
        dependent: DepKey,
        dependency: DepKey,
        *,
        lazy: bool = False,
    ) -> 'DependencyGraph':
        """Return a new graph with an added dependency edge."""
        from di_effect_core.exceptions.runtime.capacity import GraphSizeExceededError

        current = self._edges.get(dependent, pset())
        edge = DependencyEdge(dependency=dependency, lazy=lazy)
        if edge in current:
            return self

        # Check if adding these nodes would exceed the graph size limit
        new_nodes = self._nodes.add(dependent).add(dependency)
        max_size = self._max_size
        if max_size is not None and len(new_nodes) > max_size:
            raise GraphSizeExceededError(
                graph_size=len(new_nodes),
                limit=max_size,
            )

        dependencies = current.add(edge)
        return cast(
            'DependencyGraph',
            attrs.evolve(
                self,
                _nodes=new_nodes,
                _edges=self._edges.set(dependent, dependencies),
                _version=self._version + 1,
            ),
        )

    def with_registration(self, dep_key: DepKey, reg: Registration) -> 'DependencyGraph':
        """Return a new graph with updated registration metadata."""
        current = self._registry.get(dep_key)
        if current == reg:
            return self
        return cast(
            'DependencyGraph',
            attrs.evolve(
                self,
                _registry=self._registry.set(dep_key, reg),
                _version=self._version + 1,
            ),
        )

    def get_version(self) -> int:
        """Return the current graph version."""
        return self._version

    def _dependency_edges(
        self, *, include_lazy: bool = True
    ) -> Iterable[Tuple[DepKey, DepKey, bool]]:
        """Return dependency edges."""
        for dependent, dependencies in self._edges.items():
            for edge in dependencies:
                if not include_lazy and edge.lazy:
                    continue
                yield (edge.dependency, dependent, edge.lazy)

    def edge_counts(self) -> dict:
        """Return counts of total, strong, and lazy edges."""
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
        """Return strong dependencies."""
        deps: Dict[DepKey, List[DepKey]] = {node: [] for node in self._nodes}
        for dependent, dependencies in self._edges.items():
            strong = [edge.dependency for edge in dependencies if not edge.lazy]
            deps.setdefault(dependent, []).extend(strong)
        for key, values in deps.items():
            deps[key] = sorted(values, key=key_id)
        return deps

    def _strong_kernel(self) -> Tuple[GraphKernel, Dict[str, DepKey]]:
        """Return the strong-edge graph-kernel projection for this dependency graph."""
        return _strong_kernel_for_graph(self)

    def topological_sort(self) -> List[DepKey]:
        """Return nodes in topological order."""
        kernel, node_index = self._strong_kernel()
        try:
            order = kernel.topological_sort(sorter_factory=TopologicalSorter)
            return [node_index[node_id] for node_id in order if node_id in node_index]
        except CycleError as exc:
            cycle_ids = [str(item) for item in _cycle_from_exception(exc)]
            cycle = _dependency_cycle_from_ids(node_index, cycle_ids)
            if not cycle:
                cycles = self.detect_cycles()
                cycle = cycles[0] if cycles else []
            raise DependencyCycleError(cycle) from exc

    def detect_cycles(self) -> List[List[DepKey]]:
        """Detect dependency cycles in the graph."""
        kernel, node_index = self._strong_kernel()
        cycles = kernel.detect_cycles(sorter_factory=TopologicalSorter)
        if not cycles:
            return []
        cycle = _dependency_cycle_from_ids(node_index, cycles[0])
        return [cycle] if cycle else []

    def detect_cycles_full(self) -> List[List[DepKey]]:
        """Detect all cycles using optional networkx."""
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
        except _NETWORKX_EXCEPTIONS:
            return self.detect_cycles()
        return _normalize_cycles(cycles)

    def to_mermaid(self, *, include_lazy: bool = True) -> str:
        """Render the dependency graph in Mermaid format."""
        lines = [
            '%%{init: {"theme": "neutral", "flowchart": {"curve": "basis", "padding": 25}}}%%',
            'flowchart TD',
        ]
        nodes = sorted(self._nodes, key=key_id)

        for node in nodes:
            reg = self._registry.get(node)
            scope = _normalize_scope_name(reg.scope.value if reg else 'unknown')
            lines.append(f'    {_mermaid_id(node)}["{_node_name(node)}"]:::{scope}')

        edges = sorted(
            self._dependency_edges(include_lazy=include_lazy),
            key=lambda edge: (key_id(edge[0]), key_id(edge[1])),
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
        """Serialize the dependency graph to JSON."""
        nodes = sorted(self._nodes, key=key_id)
        edges = sorted(
            self._dependency_edges(include_lazy=include_lazy),
            key=lambda edge: (key_id(edge[0]), key_id(edge[1])),
        )

        data = {
            'schema_version': '1.1',
            'nodes': [
                {
                    'id': key_id(node),
                    'key_id': key_id(node),
                    'key': key_metadata(node),
                    'name': _node_name(node),
                    'scope': _normalize_scope_name(
                        self._registry[node].scope.value if node in self._registry else 'unknown'
                    ),
                    'dependencies': sorted(
                        key_id(edge.dependency)
                        for edge in self._edges.get(node, pset())
                        if include_lazy or not edge.lazy
                    ),
                }
                for node in nodes
            ],
            'edges': [
                {'from': key_id(dep), 'to': key_id(dependent), 'lazy': lazy}
                for dep, dependent, lazy in edges
            ],
            'metadata': {
                'node_count': len(nodes),
                'edge_count': len(edges),
            },
        }
        return _dump_json(data)

    def get_statistics(self) -> GraphStatistics:
        """Compute graph statistics for diagnostics."""
        nodes = sorted(self._nodes, key=key_id)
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
            max_complexity = (key_id(max_node), _node_name(max_node), dep_counts[max_node])

        kernel, _node_index = self._strong_kernel()
        is_dag = not kernel.detect_cycles(sorter_factory=TopologicalSorter)

        return GraphStatistics(
            node_count=len(nodes),
            edge_count=len(edges),
            scope_distribution=scope_counts,
            is_dag=is_dag,
            avg_dependencies=avg_dependencies,
            max_dependencies=max_complexity,
        )


# ============================================================================
# Private Helpers
# ============================================================================


def _node_name(node: DepKey) -> str:
    """Return the display label for a dependency node."""
    display = key_metadata(node).get('display')
    if isinstance(display, str) and display:
        return display
    return key_display(node)


def _mermaid_id(node: DepKey) -> str:
    """Return a Mermaid-safe node identifier."""
    return re.sub(r'[^0-9A-Za-z_]', '_', key_id(node))


def _normalize_scope_name(scope_name: str) -> str:
    """Normalize scope labels used by graph renderers."""
    if scope_name in ('scoped', 'request'):
        return 'request'
    return scope_name


def _cycle_from_exception(exc: BaseException) -> List[DepKey]:
    """Extract a cycle payload from graphlib exceptions when present."""
    args = exc.args
    if len(args) >= _CYCLE_ARGS_MIN and isinstance(args[_CYCLE_ARGS_INDEX], list):
        return cast(List[DepKey], args[_CYCLE_ARGS_INDEX])
    return []


def _normalize_cycles(cycles: Iterable[Iterable[DepKey]]) -> List[List[DepKey]]:
    """Normalize detected cycles into a stable sorted form."""
    normalized = []
    for cycle in cycles:
        items = list(cycle)
        if not items:
            continue
        normalized.append(_rotate_cycle(items))
    normalized.sort(key=_cycle_sort_key)
    return normalized


def _rotate_cycle(nodes: List[DepKey]) -> List[DepKey]:
    """Rotate a cycle so the lexicographically smallest node id comes first."""
    ids = [key_id(node) for node in nodes]
    min_id = min(ids)
    start = ids.index(min_id)
    return nodes[start:] + nodes[:start]


def _cycle_sort_key(nodes: List[DepKey]) -> Tuple[str, ...]:
    """Build the stable sort key for a normalized cycle."""
    return tuple(key_id(node) for node in nodes)


def _dependency_cycle_from_ids(
    node_index: Dict[str, DepKey],
    cycle_ids: Iterable[str],
) -> List[DepKey]:
    """Map one cycle from graph-kernel node ids back to dependency keys."""
    return [node_index[node_id] for node_id in cycle_ids if node_id in node_index]


def _strong_kernel_for_graph(graph: DependencyGraph) -> Tuple[GraphKernel, Dict[str, DepKey]]:
    """Build the shared graph-kernel projection for strong dependency edges."""
    node_index: Dict[str, DepKey] = {}
    node_ids = set()
    edge_rows = []

    for node in sorted(graph._nodes, key=key_id):
        node_id = key_id(node)
        node_index[node_id] = node
        node_ids.add(node_id)

    for dependency, dependent, _lazy in graph._dependency_edges(include_lazy=False):
        dependency_id = key_id(dependency)
        dependent_id = key_id(dependent)
        if dependency_id not in node_index:
            node_index[dependency_id] = dependency
            node_ids.add(dependency_id)
        if dependent_id not in node_index:
            node_index[dependent_id] = dependent
            node_ids.add(dependent_id)
        edge_rows.append(
            GraphEdge(
                source=dependency_id,
                relation_type=_DEPENDENCY_EDGE_KIND,
                target=dependent_id,
            )
        )
    kernel = (
        GraphKernel()
        .with_nodes(
            GraphNode(node_id=node_id, kind=_DEPENDENCY_NODE_KIND) for node_id in sorted(node_ids)
        )
        .with_edges(edge_rows)
    )
    return kernel, node_index


def _dump_json(data: dict) -> str:
    """Return dump JSON."""
    if not optional_available(_ORJSON):
        return json.dumps(data, indent=2, sort_keys=True)
    orjson = _ORJSON.require('DependencyGraph.to_json')
    payload = orjson.dumps(
        data,
        option=orjson.OPT_INDENT_2 | orjson.OPT_SORT_KEYS,
    )
    return cast(bytes, payload).decode(DEFAULT_ENCODING)
