"""Import-boundary relation graph projection."""

# ============================================================================
# Imports
# ============================================================================

from typing import Tuple

from di_effect_core.graph.kernel.graph import GraphKernel
from di_effect_core.graph.kernel.models import GraphEdge
from di_effect_core.graph.kernel.models import GraphNode
from di_effect_tooling.repo.policy.contracts.imports.boundary.model import (
    ImportBoundarySourceScopeContract,
)

# ============================================================================
# Types and Constants
# ============================================================================

_IMPORT_BOUNDARY_SOURCE_SCOPE_NODE_KIND = 'source_scope_contract'
_IMPORT_BOUNDARY_TARGET_ASSET_NODE_KIND = 'target_asset'
_IMPORT_BOUNDARY_ALLOWS_RELATION = 'allows'

# ============================================================================
# Public API
# ============================================================================


def source_scope_node_id(source_scope_id: str) -> str:
    """Return the graph node id for one source-scope contract."""
    return f'source_scope:{source_scope_id}'


def target_asset_node_id(target_asset_id: str) -> str:
    """Return the graph node id for one target asset."""
    return f'target_asset:{target_asset_id}'


def asset_id_from_target_node_id(node_id: str) -> str:
    """Return a target asset id from a target-asset graph node id."""
    prefix = 'target_asset:'
    if not node_id.startswith(prefix):
        raise ValueError(f'invalid import-boundary target node id {node_id!r}')
    return node_id[len(prefix) :]


def relation_graph(rows: Tuple[ImportBoundarySourceScopeContract, ...]) -> GraphKernel:
    """Build one GraphKernel projection for import-boundary allow relations."""
    source_nodes = (
        GraphNode(
            source_scope_node_id(row.source_scope_id),
            kind=_IMPORT_BOUNDARY_SOURCE_SCOPE_NODE_KIND,
            attributes={'source_scope_id': row.source_scope_id, 'path_prefix': row.path_prefix},
        )
        for row in rows
    )
    target_nodes = (
        GraphNode(
            target_asset_node_id(target_id),
            kind=_IMPORT_BOUNDARY_TARGET_ASSET_NODE_KIND,
            attributes={'target_asset_id': target_id},
        )
        for target_id in sorted({target_id for row in rows for target_id in row.allowed_target_ids})
    )
    return (
        GraphKernel()
        .with_nodes(source_nodes)
        .with_nodes(target_nodes)
        .with_edges(
            (
                GraphEdge(
                    source=source_scope_node_id(row.source_scope_id),
                    relation_type=_IMPORT_BOUNDARY_ALLOWS_RELATION,
                    target=target_asset_node_id(target_id),
                )
                for row in rows
                for target_id in row.allowed_target_ids
            ),
        )
    )


def allowed_target_node_ids(kernel: GraphKernel, source_scope_id: str) -> Tuple[str, ...]:
    """Return target node ids allowed by one source-scope id."""
    return tuple(
        kernel.neighbors(
            source_scope_node_id(source_scope_id),
            relation_types=(_IMPORT_BOUNDARY_ALLOWS_RELATION,),
        )
    )
