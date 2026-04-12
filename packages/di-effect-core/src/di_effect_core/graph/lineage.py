"""Lineage graph primitives.

Responsibility: Define reusable lineage nodes and edges on top of the shared graph kernel.
Usage: Use to describe asset-level upstream and downstream dependencies across packages.
Boundary: Does not ingest lineage from external systems or apply governance policy.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Iterable
from typing import Mapping
from typing import Optional
from typing import Tuple

from di_effect_compat.attrs import field
from di_effect_compat.attrs import frozen
from di_effect_core.graph.kernel import GraphEdge
from di_effect_core.graph.kernel import GraphKernel
from di_effect_core.graph.kernel import GraphNode
from di_effect_core.normalize.strings import normalize_non_empty_str

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'LineageEdge',
    'LineageGraph',
    'build_lineage_graph',
    'build_lineage_kernel',
]

# ============================================================================
# Constants
# ============================================================================

_LINEAGE_EDGE_KIND = 'lineage'
_LINEAGE_NODE_KIND = 'asset'

# ============================================================================
# Public API
# ============================================================================


@frozen
class LineageEdge:
    """Directed lineage edge between assets.

    Attributes:
        upstream (str): Stored upstream asset identifier.
        downstream (str): Stored downstream asset identifier.
        metadata (Mapping[str, Any]): Stored edge metadata.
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
    """In-memory lineage graph with upstream and downstream lookups."""

    def __init__(self) -> None:
        """Initialize an empty lineage graph."""
        self._kernel = GraphKernel()

    def add_edge(self, edge: LineageEdge) -> None:
        """Add one lineage edge to the graph."""
        self._kernel = _kernel_with_lineage_edge(self._kernel, edge)

    def add(
        self,
        upstream: Any,
        downstream: Any,
        *,
        metadata: Optional[Mapping[str, Any]] = None,
    ) -> None:
        """Create and add one lineage edge from asset-like values."""
        edge = LineageEdge(
            upstream=_normalize_asset(upstream, field='upstream'),
            downstream=_normalize_asset(downstream, field='downstream'),
            metadata=dict(metadata or {}),
        )
        self.add_edge(edge)

    def upstream_of(self, asset: Any) -> Tuple[str, ...]:
        """Return upstream assets for one asset reference."""
        key = _normalize_asset(asset, field='asset')
        return self._kernel.neighbors(
            key,
            relation_types=(_LINEAGE_EDGE_KIND,),
            direction='incoming',
        )

    def downstream_of(self, asset: Any) -> Tuple[str, ...]:
        """Return downstream assets for one asset reference."""
        key = _normalize_asset(asset, field='asset')
        return self._kernel.neighbors(
            key,
            relation_types=(_LINEAGE_EDGE_KIND,),
            direction='outgoing',
        )

    def edges(self) -> Tuple[LineageEdge, ...]:
        """Return all lineage edges in the graph."""
        return tuple(
            LineageEdge(
                upstream=edge.source,
                downstream=edge.target,
                metadata=dict(edge.attributes.items()),
            )
            for edge in self._kernel.edges(relation_types=(_LINEAGE_EDGE_KIND,))
        )

    def as_kernel(self) -> GraphKernel:
        """Return the underlying lineage kernel."""
        return self._kernel


def build_lineage_graph(edges: Iterable[LineageEdge]) -> LineageGraph:
    """Build one lineage graph from edges."""
    graph = LineageGraph()
    for edge in edges:
        graph.add_edge(edge)
    return graph


def build_lineage_kernel(
    edges: Iterable[LineageEdge],
    *,
    asset_ids: Iterable[object] = (),
) -> GraphKernel:
    """Build one graph-kernel projection from lineage edges and standalone assets."""
<<<<<<< HEAD
    normalized_assets = {
        _normalize_asset(asset_id, field='asset')
        for asset_id in asset_ids
    }
    normalized_edges = []
    for edge in edges:
        normalized_edges.append(edge)
        normalized_assets.add(edge.upstream)
        normalized_assets.add(edge.downstream)
    return GraphKernel().with_nodes(
        GraphNode(node_id=asset_id, kind=_LINEAGE_NODE_KIND)
        for asset_id in sorted(normalized_assets)
    ).with_edges(
        GraphEdge(
            source=edge.upstream,
            relation_type=_LINEAGE_EDGE_KIND,
            target=edge.downstream,
            attributes=dict(edge.metadata),
        )
        for edge in sorted(normalized_edges, key=lambda item: (item.upstream, item.downstream))
||||||| cdf0a5b61
=======
    normalized_assets = {_normalize_asset(asset_id, field='asset') for asset_id in asset_ids}
    normalized_edges = []
    for edge in edges:
        normalized_edges.append(edge)
        normalized_assets.add(edge.upstream)
        normalized_assets.add(edge.downstream)
    return (
        GraphKernel()
        .with_nodes(
            GraphNode(node_id=asset_id, kind=_LINEAGE_NODE_KIND)
            for asset_id in sorted(normalized_assets)
        )
        .with_edges(
            GraphEdge(
                source=edge.upstream,
                relation_type=_LINEAGE_EDGE_KIND,
                target=edge.downstream,
                attributes=dict(edge.metadata),
            )
            for edge in sorted(normalized_edges, key=lambda item: (item.upstream, item.downstream))
        )
>>>>>>> dev
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_asset(asset: Any, *, field: str) -> str:
    """Normalize one asset-like value to a stable lineage node identifier."""
    asset_name = getattr(asset, 'name', None)
    if asset_name is not None:
        return normalize_non_empty_str(asset_name, field=field)
    return normalize_non_empty_str(str(asset), field=field)


def _kernel_with_lineage_edge(kernel: GraphKernel, edge: LineageEdge) -> GraphKernel:
    """Return one lineage kernel with the provided edge applied."""
    return kernel.with_nodes(
        (
            GraphNode(node_id=edge.upstream, kind=_LINEAGE_NODE_KIND),
            GraphNode(node_id=edge.downstream, kind=_LINEAGE_NODE_KIND),
        )
    ).with_edges(
        (
            GraphEdge(
                source=edge.upstream,
                relation_type=_LINEAGE_EDGE_KIND,
                target=edge.downstream,
                attributes=dict(edge.metadata),
            ),
        )
    )
