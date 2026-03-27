"""Lineage graph primitives.

Responsibility: Define lineage graph nodes and edges.
Usage: Use to describe data dependencies.
Boundary: Does not ingest lineage from sources.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Dict
from typing import Iterable
from typing import Mapping
from typing import Optional
from typing import Set
from typing import Tuple

from di_effect_compat.attrs import field
from di_effect_compat.attrs import frozen
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_governance.assets import DataAssetRef

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'LineageEdge',
    'LineageGraph',
    'build_lineage_graph',
]

# ============================================================================
# Public API
# ============================================================================


@frozen
class LineageEdge:
    """Directed lineage edge between assets.

    Attributes:
        upstream (str): Stored upstream.
        downstream (str): Stored downstream.
        metadata (Mapping[str, Any]): Stored metadata.
    """

    upstream: str
    downstream: str
    metadata: Mapping[str, Any] = field(factory=dict)

    def __attrs_post_init__(self) -> None:
        """Normalize asset names and metadata.

        Raises:
            TypeError: When metadata is not a mapping.
        """
        upstream = normalize_non_empty_str(self.upstream, field='upstream')
        downstream = normalize_non_empty_str(self.downstream, field='downstream')
        object.__setattr__(self, 'upstream', upstream)
        object.__setattr__(self, 'downstream', downstream)
        if not isinstance(self.metadata, Mapping):
            raise TypeError('metadata must be a mapping')
        object.__setattr__(self, 'metadata', dict(self.metadata))


class LineageGraph:
    """In-memory lineage graph with upstream/downstream lookups."""

    def __init__(self) -> None:
        """Initialize an empty lineage graph."""
        self._edges: Tuple[LineageEdge, ...] = ()
        self._downstream: Dict[str, Set[str]] = {}
        self._upstream: Dict[str, Set[str]] = {}

    def add_edge(self, edge: LineageEdge) -> None:
        """Add a LineageEdge to the graph.

        Args:
            edge (LineageEdge): Lineage edge to add.
        """
        self._edges = (*self._edges, edge)
        self._downstream.setdefault(edge.upstream, set()).add(edge.downstream)
        self._upstream.setdefault(edge.downstream, set()).add(edge.upstream)

    def add(
        self, upstream: Any, downstream: Any, *, metadata: Optional[Mapping[str, Any]] = None
    ) -> None:
        """Create and add a lineage edge from asset values.

        Args:
            upstream (Any): Upstream asset reference.
            downstream (Any): Downstream asset reference.
            metadata (Optional[Mapping[str, Any]]): Optional metadata mapping.
        """
        edge = LineageEdge(
            upstream=_normalize_asset(upstream, field='upstream'),
            downstream=_normalize_asset(downstream, field='downstream'),
            metadata=dict(metadata or {}),
        )
        self.add_edge(edge)

    def upstream_of(self, asset: Any) -> Tuple[str, ...]:
        """Return upstream assets for a given asset.

        Args:
            asset (Any): Asset reference.

        Returns:
            Tuple[str, ...]: Tuple of upstream asset names.
        """
        key = _normalize_asset(asset, field='asset')
        return tuple(sorted(self._upstream.get(key, set())))

    def downstream_of(self, asset: Any) -> Tuple[str, ...]:
        """Return downstream assets for a given asset.

        Args:
            asset (Any): Asset reference.

        Returns:
            Tuple[str, ...]: Tuple of downstream asset names.
        """
        key = _normalize_asset(asset, field='asset')
        return tuple(sorted(self._downstream.get(key, set())))

    def edges(self) -> Tuple[LineageEdge, ...]:
        """Return all lineage edges in the graph.

        Returns:
            Tuple[LineageEdge, ...]: Tuple of lineage edges.
        """
        return tuple(self._edges)


def build_lineage_graph(edges: Iterable[LineageEdge]) -> LineageGraph:
    """Build a lineage graph from edges.

    Args:
        edges (Iterable[LineageEdge]): Input edges.

    Returns:
        LineageGraph: Computed result.
    """
    graph = LineageGraph()
    for edge in edges:
        graph.add_edge(edge)
    return graph


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_asset(asset: Any, *, field: str) -> str:
    """Normalize asset.

    Args:
        asset (Any): Input asset.
        field (str): Input field.

    Returns:
        str: Computed result.
    """
    if isinstance(asset, DataAssetRef):
        return normalize_non_empty_str(asset.name, field=field)
    return normalize_non_empty_str(str(asset), field=field)
