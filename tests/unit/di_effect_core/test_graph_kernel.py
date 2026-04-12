"""Tests for GraphKernel."""

# ============================================================================
# Imports
# ============================================================================

import pytest
from graphlib import CycleError

from di_effect_core.graph.kernel import GraphEdge
from di_effect_core.graph.kernel import GraphKernel
from di_effect_core.graph.kernel import GraphNode

<<<<<<< HEAD
# ==========================================================================
# Tests
# ==========================================================================
||||||| cdf0a5b61
=======
<<<<<<< HEAD
# ============================================================================
# Tests
# ============================================================================
||||||| cdf0a5b61
=======
# ============================================================================
# Tests
# ============================================================================
>>>>>>> dev
>>>>>>> dev


def test_graph_kernel_neighbors_and_reachable() -> None:
    kernel = GraphKernel()
    kernel = kernel.add_node('subject.a', kind='subject')
    kernel = kernel.add_node('claim.a', kind='claim')
    kernel = kernel.add_node('proof.a', kind='proof_set')
    kernel = kernel.add_edge('subject.a', 'projects_to', 'claim.a')
    kernel = kernel.add_edge('claim.a', 'proves', 'proof.a')

    assert kernel.node_ids(kind='subject') == ('subject.a',)
    assert kernel.neighbors('subject.a') == ('claim.a',)
    assert kernel.neighbors('claim.a', direction='incoming') == ('subject.a',)
    assert kernel.reachable(('subject.a',)) == ('claim.a', 'proof.a')


def test_graph_kernel_topological_sort_and_cycle_detection() -> None:
    kernel = GraphKernel()
    kernel = kernel.add_node('a', kind='subject')
    kernel = kernel.add_node('b', kind='subject')
    kernel = kernel.add_node('c', kind='subject')
    kernel = kernel.add_edge('a', 'routes_to', 'b')
    kernel = kernel.add_edge('b', 'routes_to', 'c')

    assert kernel.topological_sort() == ('a', 'b', 'c')
    assert kernel.detect_cycles() == []

    cycle_kernel = kernel.add_edge('c', 'routes_to', 'a')
    assert cycle_kernel.detect_cycles() == [['a', 'b', 'c']]
    with pytest.raises(CycleError):
        cycle_kernel.topological_sort()


def test_graph_kernel_validate_references_and_subgraph() -> None:
    kernel = GraphKernel()
    kernel = kernel.add_node('a', kind='subject')
    kernel = kernel.add_node('b', kind='subject')
    kernel = kernel.add_edge('a', 'routes_to', 'b')
    kernel = kernel.add_edge('b', 'routes_to', 'missing', strict=False)

    assert kernel.validate_references() == ['graph edge references unknown target: missing']

    subgraph = kernel.subgraph(('a', 'b'))
    assert subgraph.node_ids() == ('a', 'b')
    assert [edge.to_mapping() for edge in subgraph.edges()] == [
        {'from': 'a', 'type': 'routes_to', 'to': 'b'}
    ]


def test_graph_kernel_rejects_strict_edge_with_unknown_node() -> None:
    kernel = GraphKernel().add_node('a', kind='subject')

    with pytest.raises(ValueError, match='unknown target: b'):
        kernel.add_edge('a', 'routes_to', 'b')


def test_graph_kernel_with_nodes_and_edges() -> None:
    kernel = GraphKernel()
    kernel = kernel.with_nodes(
        (
            GraphNode(node_id='a', kind='subject'),
            GraphNode(node_id='b', kind='subject'),
        )
    )
    kernel = kernel.with_edges((GraphEdge(source='a', relation_type='routes_to', target='b'),))

    assert kernel.node_ids() == ('a', 'b')
    assert kernel.edges()[0].to_mapping() == {'from': 'a', 'type': 'routes_to', 'to': 'b'}


def test_graph_kernel_with_nodes_and_edges_type_guards() -> None:
    with pytest.raises(TypeError, match='GraphNode'):
        GraphKernel().with_nodes((object(),))  # type: ignore[arg-type]

    with pytest.raises(TypeError, match='GraphEdge'):
        GraphKernel().with_edges((object(),))  # type: ignore[arg-type]
