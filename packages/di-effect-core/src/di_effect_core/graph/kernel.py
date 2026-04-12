"""Generic directed graph kernel.

Responsibility: Provide one reusable graph substrate for repo-wide directed graph use cases.
Usage: Build domain adapters on top of this kernel instead of re-implementing adjacency and DAG logic.
Boundary: Domain semantics stay outside the kernel.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Callable
from typing import Iterable
from typing import List
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Set
from typing import Tuple
from typing import cast

from graphlib import CycleError
from graphlib import TopologicalSorter

import di_effect_compat.attrs as attrs  # noqa: PLR0402
from di_effect_core.collections.pmap import PMap
from di_effect_core.collections.pmap import pmap
from di_effect_core.collections.pset import PSet
from di_effect_core.collections.pset import pset

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'GraphEdge',
    'GraphKernel',
    'GraphNode',
]

# ============================================================================
# Types and Constants
# ============================================================================

_DIRECTION_INCOMING = 'incoming'
_DIRECTION_OUTGOING = 'outgoing'
_CYCLE_ARGS_MIN = 2
_CYCLE_ARGS_INDEX = 1

# ============================================================================
# Early Helpers
# ============================================================================


def _to_pmap(value: Optional[Mapping[str, object]]) -> PMap[str, object]:
    if value is None:
        return pmap()
    return pmap(dict(value))


# ============================================================================
# Public API
# ============================================================================


@attrs.frozen
class GraphNode:
    """One typed node in the graph kernel."""

    node_id: str
    kind: str
    attributes: PMap[str, object] = attrs.field(factory=pmap, converter=_to_pmap)

    def to_mapping(self) -> dict:
        """Return one JSON-friendly node mapping."""
        payload = {'id': self.node_id, 'kind': self.kind}
        payload.update(dict(self.attributes.items()))
        return payload


@attrs.frozen
class GraphEdge:
    """One typed directed edge in the graph kernel."""

    source: str
    relation_type: str
    target: str
    attributes: PMap[str, object] = attrs.field(factory=pmap, converter=_to_pmap)

    def to_mapping(self) -> dict:
        """Return one JSON-friendly relationship mapping."""
        payload = {'from': self.source, 'type': self.relation_type, 'to': self.target}
        payload.update(dict(self.attributes.items()))
        return payload


@attrs.frozen
class GraphKernel:
    """Persistent directed graph with typed nodes and edges."""

    _nodes: PMap[str, GraphNode] = attrs.field(factory=pmap, alias='_nodes')
    _outgoing: PMap[str, PSet[GraphEdge]] = attrs.field(factory=pmap, alias='_outgoing')
    _incoming: PMap[str, PSet[GraphEdge]] = attrs.field(factory=pmap, alias='_incoming')
    _version: int = attrs.field(default=0, alias='_version')

    def add_node(
        self,
        node_id: str,
        *,
        kind: str,
        attributes: Optional[Mapping[str, object]] = None,
    ) -> 'GraphKernel':
        """Return a new graph with one node added or replaced."""
        normalized_node_id = _normalize_token(node_id, field='node_id')
        normalized_kind = _normalize_token(kind, field='kind')
        node = GraphNode(
            node_id=normalized_node_id,
            kind=normalized_kind,
            attributes=attributes,
        )
        current = self._nodes.get(normalized_node_id)
        outgoing = self._outgoing
        incoming = self._incoming
        if normalized_node_id not in outgoing:
            outgoing = outgoing.set(normalized_node_id, pset())
        if normalized_node_id not in incoming:
            incoming = incoming.set(normalized_node_id, pset())
        if current == node and outgoing == self._outgoing and incoming == self._incoming:
            return self
        return cast(
            'GraphKernel',
            attrs.evolve(
                self,
                _nodes=self._nodes.set(normalized_node_id, node),
                _outgoing=outgoing,
                _incoming=incoming,
                _version=self._version + 1,
            ),
        )

    def add_edge(
        self,
        source: str,
        relation_type: str,
        target: str,
        *,
        attributes: Optional[Mapping[str, object]] = None,
        strict: bool = True,
    ) -> 'GraphKernel':
        """Return a new graph with one directed edge added."""
        normalized_source = _normalize_token(source, field='source')
        normalized_relation_type = _normalize_token(relation_type, field='relation_type')
        normalized_target = _normalize_token(target, field='target')
        if strict:
            missing = []
            if normalized_source not in self._nodes:
                missing.append(f'unknown source: {normalized_source}')
            if normalized_target not in self._nodes:
                missing.append(f'unknown target: {normalized_target}')
            if missing:
                raise ValueError(', '.join(missing))
        edge = GraphEdge(
            source=normalized_source,
            relation_type=normalized_relation_type,
            target=normalized_target,
            attributes=attributes,
        )
        outgoing_edges = self._outgoing.get(normalized_source, pset())
        if edge in outgoing_edges:
            return self
        incoming_edges = self._incoming.get(normalized_target, pset())
        return cast(
            'GraphKernel',
            attrs.evolve(
                self,
                _outgoing=self._outgoing.set(normalized_source, outgoing_edges.add(edge)),
                _incoming=self._incoming.set(normalized_target, incoming_edges.add(edge)),
                _version=self._version + 1,
            ),
        )

    def with_nodes(self, nodes: Iterable[GraphNode]) -> 'GraphKernel':
        """Return a new graph with multiple nodes applied in order."""
        updated = self
        for node in nodes:
            if not isinstance(node, GraphNode):
                raise TypeError('graph nodes must be GraphNode instances')
            updated = updated.add_node(
                node.node_id,
                kind=node.kind,
                attributes=dict(node.attributes.items()),
            )
        return updated

    def with_edges(
        self,
        edges: Iterable[GraphEdge],
        *,
        strict: bool = True,
    ) -> 'GraphKernel':
        """Return a new graph with multiple directed edges applied in order."""
        updated = self
        for edge in edges:
            if not isinstance(edge, GraphEdge):
                raise TypeError('graph edges must be GraphEdge instances')
            updated = updated.add_edge(
                edge.source,
                edge.relation_type,
                edge.target,
                attributes=dict(edge.attributes.items()),
                strict=strict,
            )
        return updated

    def get_version(self) -> int:
        """Return the current graph version."""
        return self._version

    def node_ids(self, *, kind: Optional[str] = None) -> Tuple[str, ...]:
        """Return sorted node identifiers."""
        if kind is None:
            return tuple(sorted(self._nodes))
        normalized_kind = _normalize_token(kind, field='kind')
        return tuple(
            node.node_id
            for node in sorted(self._nodes.values(), key=lambda item: item.node_id)
            if node.kind == normalized_kind
        )

    def nodes(self, *, kind: Optional[str] = None) -> Tuple[GraphNode, ...]:
        """Return sorted nodes, optionally filtered by kind."""
        if kind is None:
            return tuple(sorted(self._nodes.values(), key=lambda item: item.node_id))
        normalized_kind = _normalize_token(kind, field='kind')
        return tuple(
            node
            for node in sorted(self._nodes.values(), key=lambda item: item.node_id)
            if node.kind == normalized_kind
        )

    def edges(self, *, relation_types: Optional[Iterable[str]] = None) -> Tuple[GraphEdge, ...]:
        """Return sorted edges, optionally filtered by relation type."""
        allowed_types = _normalized_types(relation_types)
        edges = []
        for edge_set in self._outgoing.values():
            for edge in edge_set:
                if allowed_types is not None and edge.relation_type not in allowed_types:
                    continue
                edges.append(edge)
        edges.sort(key=lambda item: (item.source, item.relation_type, item.target))
        return tuple(edges)

    def _edge_sets_for_direction(self, direction: str) -> PMap[str, PSet[GraphEdge]]:
        if direction == _DIRECTION_OUTGOING:
            return self._outgoing
        if direction == _DIRECTION_INCOMING:
            return self._incoming
        raise ValueError('graph direction must be incoming or outgoing')

    def neighbors(
        self,
        node_id: str,
        *,
        relation_types: Optional[Iterable[str]] = None,
        direction: str = _DIRECTION_OUTGOING,
    ) -> Tuple[str, ...]:
        """Return sorted neighbor identifiers for one node."""
        normalized_node_id = _normalize_token(node_id, field='node_id')
        edge_sets = self._edge_sets_for_direction(direction)
        allowed_types = _normalized_types(relation_types)
        neighbors = set()
        for edge in edge_sets.get(normalized_node_id, pset()):
            if allowed_types is not None and edge.relation_type not in allowed_types:
                continue
            if direction == _DIRECTION_OUTGOING:
                neighbors.add(edge.target)
            else:
                neighbors.add(edge.source)
        return tuple(sorted(neighbors))

    def reachable(
        self,
        start_node_ids: Sequence[str],
        *,
        relation_types: Optional[Iterable[str]] = None,
        direction: str = _DIRECTION_OUTGOING,
    ) -> Tuple[str, ...]:
        """Return sorted reachable node identifiers excluding the starting nodes."""
        seeds = tuple(
            sorted({_normalize_token(node_id, field='node_id') for node_id in start_node_ids})
        )
        if not seeds:
            return ()
        seen = set(seeds)
        queue = list(seeds)
        reachable_ids = set()
        while queue:
            current = queue.pop(0)
            for neighbor in self.neighbors(
                current,
                relation_types=relation_types,
                direction=direction,
            ):
                if neighbor in seen:
                    continue
                seen.add(neighbor)
                reachable_ids.add(neighbor)
                queue.append(neighbor)
        return tuple(sorted(reachable_ids))

    def subgraph(self, node_ids: Sequence[str]) -> 'GraphKernel':
        """Return one induced subgraph for the selected node identifiers."""
        selected_ids = tuple(
            sorted({_normalize_token(node_id, field='node_id') for node_id in node_ids})
        )
        selected = set(selected_ids)
        selected_nodes = [
            node
            for node_id in selected_ids
            for node in [self._nodes.get(node_id)]
            if node is not None
        ]
<<<<<<< HEAD
        return GraphKernel().with_nodes(
            selected_nodes
        ).with_edges(
            edge
            for edge in self.edges()
            if edge.source in selected and edge.target in selected
||||||| cdf0a5b61
=======
        return (
            GraphKernel()
            .with_nodes(selected_nodes)
            .with_edges(
                edge for edge in self.edges() if edge.source in selected and edge.target in selected
            )
>>>>>>> dev
        )

    def validate_references(self) -> List[str]:
        """Return reference issues for edges pointing at missing nodes."""
        issues = []
        node_ids = set(self._nodes)
        for edge in self.edges():
            if edge.source not in node_ids:
                issues.append(f'graph edge references unknown source: {edge.source}')
            if edge.target not in node_ids:
                issues.append(f'graph edge references unknown target: {edge.target}')
        return issues

    def topological_sort(
        self,
        *,
        relation_types: Optional[Iterable[str]] = None,
        sorter_factory: Callable[[], TopologicalSorter] = TopologicalSorter,
    ) -> Tuple[str, ...]:
        """Return nodes in topological order for the selected edge types."""
        predecessors = _predecessor_map(self._nodes, self.edges(relation_types=relation_types))
        sorter = sorter_factory()
        for node_id in sorted(predecessors):
            sorter.add(node_id, *sorted(predecessors[node_id]))
        return tuple(sorter.static_order())

    def detect_cycles(
        self,
        *,
        relation_types: Optional[Iterable[str]] = None,
        sorter_factory: Callable[[], TopologicalSorter] = TopologicalSorter,
    ) -> List[List[str]]:
        """Return normalized cycle lists for the selected edge types."""
        try:
            self.topological_sort(
                relation_types=relation_types,
                sorter_factory=sorter_factory,
            )
        except CycleError as exc:
            cycle = _cycle_from_exception(exc)
            return [cycle] if cycle else []
        return []


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_token(value: object, *, field: str) -> str:
    text = str(value or '').strip()
    if not text:
        raise ValueError(f'graph {field} must be non-empty')
    return text


def _normalized_types(value: Optional[Iterable[str]]) -> Optional[Set[str]]:
    if value is None:
        return None
    normalized = {_normalize_token(item, field='relation_type') for item in value}
    return normalized or None


def _predecessor_map(
    nodes: Mapping[str, GraphNode],
    edges: Iterable[GraphEdge],
) -> dict:
    predecessors = {node_id: set() for node_id in nodes}
    for edge in edges:
        if edge.source not in predecessors or edge.target not in predecessors:
            continue
        predecessors[edge.target].add(edge.source)
    return predecessors


def _cycle_from_exception(exc: CycleError) -> List[str]:
    if len(exc.args) < _CYCLE_ARGS_MIN or not isinstance(exc.args[_CYCLE_ARGS_INDEX], list):
        return []
    cycle = [str(item).strip() for item in exc.args[_CYCLE_ARGS_INDEX] if str(item).strip()]
    return _normalize_cycle(cycle)


def _normalize_cycle(cycle: Sequence[str]) -> List[str]:
    if not cycle:
        return []
    unique_cycle = list(cycle)
    if len(unique_cycle) > 1 and unique_cycle[0] == unique_cycle[-1]:
        unique_cycle = unique_cycle[:-1]
    if not unique_cycle:
        return []
    smallest = min(unique_cycle)
    start = unique_cycle.index(smallest)
    return unique_cycle[start:] + unique_cycle[:start]
