"""Tests for di_effect_governance.lineage."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_core.graph.lineage import LineageEdge
from di_effect_core.graph.lineage import LineageGraph
from di_effect_core.graph.lineage import build_lineage_graph
from di_effect_governance.catalog.assets import DataAssetRef

# ============================================================================
# Tests
# ============================================================================


def test_lineage_edge_metadata_type_guard() -> None:
    with pytest.raises(TypeError):
        LineageEdge(upstream='a', downstream='b', metadata=['bad'])


def test_lineage_graph_add_and_query() -> None:
    graph = LineageGraph()
    graph.add(' upstream ', 'downstream')
    graph.add(DataAssetRef(name='downstream'), DataAssetRef(name='leaf'))
    assert graph.upstream_of('downstream') == ('upstream',)
    assert graph.downstream_of('downstream') == ('leaf',)
    assert any(edge.upstream == 'upstream' for edge in graph.edges())


def test_build_lineage_graph() -> None:
    edges = [LineageEdge(upstream='a', downstream='b')]
    graph = build_lineage_graph(edges)
    assert graph.downstream_of('a') == ('b',)
