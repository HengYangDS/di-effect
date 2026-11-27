"""Tests for GraphKernel."""

# ============================================================================
# Imports
# ============================================================================

from graphlib import CycleError
from typing import cast

import pytest

from di_effect_core.graph.kernel.graph import GraphKernel
from di_effect_core.graph.kernel.models import GraphEdge
from di_effect_core.graph.kernel.models import GraphNode

# ============================================================================
# Tests
# ============================================================================


def test_graph_kernel_neighbors_and_reachable() -> None:
    kernel = GraphKernel()
    kernel = kernel.add_node("subject.a", kind="subject")
    kernel = kernel.add_node("spec.a", kind="spec")
    kernel = kernel.add_node("proof.a", kind="proof_set")
    kernel = kernel.add_edge("subject.a", "projects_to", "spec.a")
    kernel = kernel.add_edge("spec.a", "proven_by", "proof.a")

    assert kernel.node_ids(kind="subject") == ("subject.a",)
    assert kernel.neighbors("subject.a") == ("spec.a",)
    assert kernel.neighbors("spec.a", direction="incoming") == ("subject.a",)
    assert set(kernel.reachable(("subject.a",))) == {"spec.a", "proof.a"}


def test_graph_kernel_topological_sort_and_cycle_detection() -> None:
    kernel = GraphKernel()
    kernel = kernel.add_node("a", kind="subject")
    kernel = kernel.add_node("b", kind="subject")
    kernel = kernel.add_node("c", kind="subject")
    kernel = kernel.add_edge("a", "routes_to", "b")
    kernel = kernel.add_edge("b", "routes_to", "c")

    assert kernel.topological_sort() == ("a", "b", "c")
    assert kernel.detect_cycles() == []

    cycle_kernel = kernel.add_edge("c", "routes_to", "a")
    assert cycle_kernel.detect_cycles() == [["a", "b", "c"]]
    with pytest.raises(CycleError):
        cycle_kernel.topological_sort()


@pytest.mark.parametrize("selected_ids", [("a", "b"), ("a", "b", "missing")])
def test_graph_kernel_validate_references_and_subgraph(selected_ids: tuple[str, ...]) -> None:
    kernel = GraphKernel()
    kernel = kernel.add_node("a", kind="subject")
    kernel = kernel.add_node("b", kind="subject")
    kernel = kernel.add_edge("a", "routes_to", "b")
    kernel = kernel.add_edge("b", "routes_to", "missing", strict=False)

    assert kernel.validate_references() == ["graph edge references unknown target: missing"]

    subgraph = kernel.subgraph(selected_ids)
    assert subgraph.node_ids() == ("a", "b")
    assert [edge.to_mapping() for edge in subgraph.edges()] == [
        {"from": "a", "type": "routes_to", "to": "b"}
    ]
    assert subgraph.validate_references() == []
    assert kernel.node_ids() == ("a", "b")
    assert len(kernel.edges()) == 2


def test_graph_kernel_rejects_strict_edge_with_unknown_node() -> None:
    kernel = GraphKernel().add_node("a", kind="subject")

    with pytest.raises(ValueError, match="unknown target: b"):
        kernel.add_edge("a", "routes_to", "b")


def test_graph_kernel_with_nodes_and_edges() -> None:
    kernel = GraphKernel()
    kernel = kernel.with_nodes(
        (
            GraphNode(node_id="a", kind="subject"),
            GraphNode(node_id="b", kind="subject"),
        )
    )
    kernel = kernel.with_edges((GraphEdge(source="a", relation_type="routes_to", target="b"),))

    assert kernel.node_ids() == ("a", "b")
    assert kernel.edges()[0].to_mapping() == {"from": "a", "type": "routes_to", "to": "b"}


def test_graph_kernel_with_nodes_and_edges_type_guards() -> None:
    with pytest.raises(TypeError, match="GraphNode"):
        GraphKernel().with_nodes(cast("tuple[GraphNode, ...]", (object(),)))

    with pytest.raises(TypeError, match="GraphEdge"):
        GraphKernel().with_edges(cast("tuple[GraphEdge, ...]", (object(),)))


@pytest.mark.parametrize(
    ("seed", "direction", "expected"),
    [("a", "outgoing", ("b", "c")), ("c", "incoming", ("a", "b"))],
)
def test_graph_kernel_reachable_keeps_iterator_filter_across_hops(
    seed: str,
    direction: str,
    expected: tuple[str, ...],
) -> None:
    kernel = GraphKernel().with_nodes(
        GraphNode(node_id=node_id, kind="subject")
        for node_id in ("a", "b", "c", "other-parent", "other-child")
    )
    kernel = kernel.add_edge("a", "routes_to", "b").add_edge("b", "routes_to", "c")
    kernel = kernel.add_edge("b", "mentions", "other-child")
    kernel = kernel.add_edge("other-parent", "mentions", "b")

    assert (
        kernel.reachable((seed,), relation_types=iter(("routes_to",)), direction=direction)
        == expected
    )
    assert kernel.reachable((seed,), relation_types=("routes_to",), direction=direction) == expected


def test_graph_kernel_empty_relation_filter_selects_no_edges() -> None:
    kernel = GraphKernel().add_node("a", kind="subject").add_node("b", kind="subject")
    kernel = kernel.add_edge("a", "routes_to", "b")

    assert kernel.edges(relation_types=()) == ()
    assert kernel.edges(relation_types=None) == kernel.edges()


@pytest.mark.parametrize(("seed", "direction"), [("a", "outgoing"), ("b", "incoming")])
def test_graph_kernel_empty_relation_filter_selects_no_neighbors_or_reachable_nodes(
    seed: str, direction: str
) -> None:
    kernel = GraphKernel().add_node("a", kind="subject").add_node("b", kind="subject")
    kernel = kernel.add_edge("a", "routes_to", "b")

    assert kernel.neighbors(seed, relation_types=(), direction=direction) == ()
    assert kernel.reachable((seed,), relation_types=(), direction=direction) == ()


def test_graph_kernel_empty_relation_filter_excludes_cycles_from_dag_queries() -> None:
    kernel = GraphKernel().add_node("a", kind="subject").add_node("b", kind="subject")
    kernel = kernel.add_edge("a", "routes_to", "b").add_edge("b", "routes_to", "a")

    assert kernel.topological_sort(relation_types=()) == ("a", "b")
    assert kernel.detect_cycles(relation_types=()) == []
    assert kernel.detect_cycles() == [["a", "b"]]


def test_graph_kernel_updates_preserve_prior_snapshots_and_adjacency() -> None:
    original = GraphKernel().add_node("dataset", kind="data", attributes={"owner": "source"})
    assert original.get_version() == 1
    assert original.add_node("dataset", kind="data", attributes={"owner": "source"}) is original

    linked = original.add_node("job", kind="compute").add_edge("dataset", "feeds", "job")
    assert linked.get_version() == 3
    assert linked.add_edge("dataset", "feeds", "job") is linked
    updated = linked.add_node("dataset", kind="data", attributes={"owner": "target"})

    assert updated.get_version() == 4
    assert original.node_ids() == ("dataset",)
    assert original.edges() == ()
    assert linked.nodes(kind="data")[0].attributes["owner"] == "source"
    assert updated.nodes(kind="data")[0].attributes["owner"] == "target"
    assert updated.nodes() == (*updated.nodes(kind="data"), *updated.nodes(kind="compute"))
    assert updated.neighbors("dataset") == ("job",)
    assert updated.neighbors("job", direction="incoming") == ("dataset",)
    assert updated.reachable(()) == ()


def test_graph_kernel_reports_dangling_edges_without_admitting_them_to_dag() -> None:
    kernel = GraphKernel().add_node("job", kind="compute")
    dangling = kernel.add_edge("missing", "feeds", "job", strict=False)

    assert dangling.validate_references() == ["graph edge references unknown source: missing"]
    assert dangling.topological_sort() == ("job",)
    assert dangling.nodes(kind="data") == ()
    assert kernel.edges() == ()
    with pytest.raises(ValueError, match="unknown source: missing"):
        kernel.add_edge("missing", "feeds", "job")


@pytest.mark.parametrize("direction", ["both", ""])
def test_graph_kernel_rejects_unknown_traversal_direction(direction: str) -> None:
    kernel = GraphKernel().add_node("job", kind="compute")
    with pytest.raises(ValueError, match="direction must be incoming or outgoing"):
        kernel.neighbors("job", direction=direction)


def test_graph_kernel_rejects_blank_identity_without_mutation() -> None:
    kernel = GraphKernel().add_node("job", kind="compute")
    with pytest.raises(ValueError, match="node_id must be non-empty"):
        kernel.add_node(" ", kind="data")
    with pytest.raises(ValueError, match="relation_type must be non-empty"):
        kernel.add_edge("job", " ", "job")
    assert kernel.get_version() == 1
    assert kernel.node_ids() == ("job",)
    assert kernel.edges() == ()
