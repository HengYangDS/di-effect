"""Tests for di_effect_core.graph.lineage."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_core.graph.lineage import LineageEdge
from di_effect_core.graph.lineage import LineageGraph
from di_effect_core.graph.lineage import build_lineage_graph
from di_effect_core.graph.lineage import build_lineage_kernel

# ============================================================================
# Private Helpers
# ============================================================================


class _NamedAssetRef:
    def __init__(self, name: str) -> None:
        self.name = name


# ============================================================================
# Tests
# ============================================================================


def test_lineage_edge_metadata_type_guard() -> None:
    with pytest.raises(TypeError):
        LineageEdge(upstream='a', downstream='b', metadata=['bad'])


def test_lineage_graph_add_and_query() -> None:
    graph = LineageGraph()
    graph.add(' upstream ', 'downstream')
    graph.add(_NamedAssetRef('downstream'), _NamedAssetRef('leaf'))
    assert graph.upstream_of('downstream') == ('upstream',)
    assert graph.downstream_of('downstream') == ('leaf',)
    assert {(edge.upstream, edge.downstream) for edge in graph.edges()} == {
        ('upstream', 'downstream'),
        ('downstream', 'leaf'),
    }


def test_build_lineage_graph() -> None:
    edges = [LineageEdge(upstream='a', downstream='b')]
    graph = build_lineage_graph(edges)
    assert graph.downstream_of('a') == ('b',)


def test_build_lineage_kernel_supports_standalone_assets() -> None:
    kernel = build_lineage_kernel(
        [LineageEdge(upstream='raw', downstream='stage', metadata={'kind': 'copy'})],
        asset_ids=('isolated',),
    )

    assert kernel.node_ids(kind='asset') == ('isolated', 'raw', 'stage')
    assert kernel.reachable(('raw',), relation_types=('lineage',)) == ('stage',)
    assert kernel.edges(relation_types=('lineage',))[0].attributes['kind'] == 'copy'
