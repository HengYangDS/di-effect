"""Tests for DependencyGraph."""

# ============================================================================
# Imports
# ============================================================================

from typing import NoReturn

import pytest

import di_effect_core.graph.core as graph_module
import di_effect_foundation.runtime.attrs as attrs
from di_effect_core.collections.pset import pset
from di_effect_core.exceptions.resolution.cycle import DependencyCycleError
from di_effect_core.graph.core import DependencyGraph
from di_effect_core.graph.core import _cycle_from_exception
from di_effect_core.graph.core import _dump_json
from di_effect_core.graph.core import _normalize_cycles
from di_effect_core.graph.edge import DependencyEdge
from di_effect_core.keys.core import TypeKey
from di_effect_core.keys.identity import key_id
from di_effect_core.registry.registration import Registration
from di_effect_core.registry.scope import Scope
from di_effect_foundation.runtime.map_backend import map_backend
from di_effect_foundation.stdlib.graphlib import CycleError
from tests._json import parse_json_mapping_text
from tests._namespace import TestNamespace

# ============================================================================
# Private Helpers
# ============================================================================


class Foo:
    pass


class Bar:
    pass


# ============================================================================
# Tests
# ============================================================================


def test_graph_exports() -> None:
    graph = DependencyGraph()
    foo_key = TypeKey(Foo)
    bar_key = TypeKey(Bar)
    graph = graph.add_edge(foo_key, bar_key)
    graph = graph.with_registration(
        foo_key, Registration(factory=Foo, scope=Scope.SINGLETON, version=0)
    )

    mermaid = graph.to_mermaid()
    assert 'Foo' in mermaid

    data = parse_json_mapping_text(graph.to_json())
    assert data['schema_version'] == '1.1'
    assert data['metadata']['node_count'] == 2
    assert data['nodes'][0]['key_id'].startswith('type:')
    assert data['nodes'][0]['id'] == data['nodes'][0]['key_id']
    assert data['nodes'][0]['name']
    assert data['edges'][0]['lazy'] is False


def test_graph_mermaid_maps_scoped_to_request() -> None:
    class FakeScope:
        value = 'scoped'

    graph = DependencyGraph()
    foo_key = TypeKey(Foo)
    bar_key = TypeKey(Bar)
    graph = graph.add_edge(foo_key, bar_key)
    graph = graph.with_registration(
        foo_key, Registration(factory=Foo, scope=FakeScope(), version=0)
    )

    mermaid = graph.to_mermaid()
    assert ':::request' in mermaid
    assert ':::scoped' not in mermaid


def test_graph_ignores_lazy_edges_for_cycles() -> None:
    graph = DependencyGraph()
    foo_key = TypeKey(Foo)
    bar_key = TypeKey(Bar)
    graph = graph.add_edge(foo_key, bar_key, lazy=True)
    graph = graph.add_edge(bar_key, foo_key)

    assert graph.detect_cycles() == []


def test_graph_duplicate_edges_and_registration_noop() -> None:
    graph = DependencyGraph()
    foo_key = TypeKey(Foo)
    bar_key = TypeKey(Bar)

    graph = graph.add_edge(foo_key, bar_key)
    same = graph.add_edge(foo_key, bar_key)
    assert same is graph

    reg = Registration(factory=Foo, scope=Scope.SINGLETON, version=0)
    graph = graph.with_registration(foo_key, reg)
    same_reg = graph.with_registration(foo_key, reg)
    assert same_reg is graph


def test_graph_topological_sort_and_cycle_error() -> None:
    graph = DependencyGraph()
    foo_key = TypeKey(Foo)
    bar_key = TypeKey(Bar)
    graph = graph.add_edge(foo_key, bar_key)

    order = graph.topological_sort()
    assert order.index(bar_key) < order.index(foo_key)

    cycle_graph = DependencyGraph().add_edge(foo_key, bar_key).add_edge(bar_key, foo_key)
    assert cycle_graph.detect_cycles()
    with pytest.raises(DependencyCycleError):
        cycle_graph.topological_sort()


def test_graph_topological_sort_fallback_cycle(monkeypatch: pytest.MonkeyPatch) -> None:
    class DummySorter:
        def __init__(self) -> None:
            self._items = []

        def add(self, node: object, *deps: object) -> None:
            self._items.append((node, deps))

        def static_order(self) -> NoReturn:
            raise CycleError('boom')

    monkeypatch.setattr(graph_module, 'TopologicalSorter', DummySorter)

    graph = DependencyGraph()
    graph = graph.add_edge(TypeKey(Foo), TypeKey(Bar))
    with pytest.raises(DependencyCycleError):
        graph.topological_sort()


def test_graph_statistics_and_exports() -> None:
    graph = DependencyGraph()
    foo_key = TypeKey(Foo)
    bar_key = TypeKey(Bar)

    graph = graph.add_edge(bar_key, foo_key)
    graph = graph.add_edge(foo_key, bar_key, lazy=True)
    graph = graph.with_registration(
        foo_key, Registration(factory=Foo, scope=Scope.REQUEST, version=1)
    )
    graph = graph.with_registration(
        bar_key, Registration(factory=Bar, scope=Scope.SESSION, version=2)
    )

    strong_edges = list(graph._dependency_edges(include_lazy=False))
    assert strong_edges
    assert all(not edge[2] for edge in strong_edges)

    mermaid = graph.to_mermaid()
    assert ':::request' in mermaid
    assert ':::session' in mermaid

    data = parse_json_mapping_text(graph.to_json())
    assert data['schema_version'] == '1.1'
    assert data['metadata']['node_count'] == 2
    assert data['metadata']['edge_count'] == 2

    nodes = {node['key_id']: node for node in data['nodes']}
    assert nodes[key_id(bar_key)]['dependencies'] == [key_id(foo_key)]
    assert nodes[key_id(foo_key)]['scope'] == 'request'
    assert nodes[key_id(bar_key)]['scope'] == 'session'
    assert any(edge['lazy'] for edge in data['edges'])

    strong_only = parse_json_mapping_text(graph.to_json(include_lazy=False))
    assert strong_only['metadata']['edge_count'] == 1
    assert all(not edge['lazy'] for edge in strong_only['edges'])
    nodes = {node['key_id']: node for node in strong_only['nodes']}
    assert nodes[key_id(foo_key)]['dependencies'] == []
    assert nodes[key_id(bar_key)]['dependencies'] == [key_id(foo_key)]

    edge_counts = graph.edge_counts()
    assert edge_counts['total'] == 2
    assert edge_counts['strong'] == 1
    assert edge_counts['lazy'] == 1

    stats = graph.get_statistics()
    stats_dict = stats.to_dict()
    assert stats_dict['node_count'] == 2
    assert stats_dict['scope_distribution']['request'] == 1
    assert stats_dict['max_dependencies']['count'] == 1


def test_graph_statistics_detects_cycle() -> None:
    foo_key = TypeKey(Foo)
    bar_key = TypeKey(Bar)
    graph = DependencyGraph().add_edge(foo_key, bar_key).add_edge(bar_key, foo_key)
    stats = graph.get_statistics()
    assert stats.is_dag is False


def test_graph_cycle_from_exception_empty_cycle() -> None:
    assert _cycle_from_exception(CycleError('boom')) == []


def test_graph_detect_cycles_full_falls_back_without_networkx(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    foo_key = TypeKey(Foo)
    bar_key = TypeKey(Bar)
    graph = DependencyGraph().add_edge(foo_key, bar_key).add_edge(bar_key, foo_key)

    stub = TestNamespace(available=False)
    monkeypatch.setattr(graph_module, '_NETWORKX', stub)

    assert graph.detect_cycles_full() == graph.detect_cycles()


def test_graph_detect_cycles_full_uses_networkx(monkeypatch: pytest.MonkeyPatch) -> None:
    foo_key = TypeKey(Foo)
    bar_key = TypeKey(Bar)
    graph = DependencyGraph().add_edge(foo_key, bar_key).add_edge(bar_key, foo_key)

    class DummyGraph:
        def __init__(self) -> None:
            self.edges = []
            self.nodes = []

        def add_node(self, node: object) -> None:
            self.nodes.append(node)

        def add_edge(self, src: object, dst: object) -> None:
            self.edges.append((src, dst))

    def simple_cycles(_graph: object) -> object:
        return [[bar_key, foo_key]]

    stub = TestNamespace(
        available=True,
        DiGraph=DummyGraph,
        simple_cycles=simple_cycles,
        require=lambda _feature: TestNamespace(
            DiGraph=DummyGraph,
            simple_cycles=simple_cycles,
        ),
    )
    monkeypatch.setattr(graph_module, '_NETWORKX', stub)

    cycles = graph.detect_cycles_full()
    assert len(cycles) == 1
    cycle_ids = [key_id(key) for key in cycles[0]]
    assert cycle_ids == sorted(cycle_ids)


def test_graph_dump_json_uses_orjson(monkeypatch: pytest.MonkeyPatch) -> None:
    def _dumps(_data: object, option: object = None) -> bytes:
        return b'{"ok": true}'

    orjson_stub = TestNamespace(
        available=True,
        OPT_INDENT_2=1,
        OPT_SORT_KEYS=2,
        dumps=_dumps,
        require=lambda _feature: TestNamespace(
            OPT_INDENT_2=1,
            OPT_SORT_KEYS=2,
            dumps=_dumps,
        ),
    )

    monkeypatch.setattr(graph_module, '_ORJSON', orjson_stub)
    payload = _dump_json({'a': 1})
    assert payload == '{"ok": true}'


def test_graph_dump_json_falls_back_without_orjson(monkeypatch: pytest.MonkeyPatch) -> None:
    orjson_stub = TestNamespace(available=False)
    monkeypatch.setattr(graph_module, '_ORJSON', orjson_stub)
    payload = _dump_json({'b': 2, 'a': 1})
    parsed = parse_json_mapping_text(payload)
    assert parsed == {'a': 1, 'b': 2}


def test_graph_statistics_empty_graph() -> None:
    graph = DependencyGraph()
    stats = graph.get_statistics()
    assert stats.node_count == 0
    assert stats.edge_count == 0
    assert stats.max_dependencies is None


def test_graph_statistics_handles_missing_dependent() -> None:
    foo_key = TypeKey(Foo)
    bar_key = TypeKey(Bar)
    graph = DependencyGraph()
    graph = attrs.evolve(
        graph,
        _nodes=pset([bar_key]),
        _edges=map_backend({foo_key: pset([DependencyEdge(dependency=bar_key)])}),
    )

    stats = graph.get_statistics()
    assert stats.node_count == 1
    assert stats.edge_count == 1


def test_graph_detect_cycles_full_handles_networkx_error(monkeypatch: pytest.MonkeyPatch) -> None:
    foo_key = TypeKey(Foo)
    bar_key = TypeKey(Bar)
    graph = DependencyGraph().add_edge(foo_key, bar_key).add_edge(bar_key, foo_key)

    class BrokenGraph:
        def __init__(self) -> None:
            pass

        def add_node(self, _node: object) -> NoReturn:
            raise RuntimeError('boom')

        def add_edge(self, _src: object, _dst: object) -> NoReturn:
            raise RuntimeError('boom')

    stub = TestNamespace(
        available=True,
        DiGraph=BrokenGraph,
        simple_cycles=lambda _graph: [],
        require=lambda _feature: TestNamespace(
            DiGraph=BrokenGraph,
            simple_cycles=lambda _graph: [],
        ),
    )
    monkeypatch.setattr(graph_module, '_NETWORKX', stub)

    assert graph.detect_cycles_full() == graph.detect_cycles()


def test_graph_normalize_cycles_skips_empty() -> None:
    foo_key = TypeKey(Foo)
    cycles = _normalize_cycles([[], [foo_key]])
    assert cycles == [[foo_key]]


def test_graph_node_name_falls_back(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(graph_module, 'key_metadata', lambda _node: {'display': None})
    monkeypatch.setattr(graph_module, 'key_display', lambda _node: 'fallback')
    assert graph_module._node_name(TypeKey(Foo)) == 'fallback'
