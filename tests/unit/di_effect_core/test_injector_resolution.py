"""Tests for ``di_effect_core.injector.resolution``."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.graph.core import DependencyGraph
from di_effect_core.injector.resolution import collect_unresolved_edges
from di_effect_core.keys.core import TypeKey
from di_effect_core.registry.registration import Registration
from di_effect_core.registry.scope import Scope

# ============================================================================
# Private Helpers
# ============================================================================


class Foo:
    pass


class Bar:
    pass


class Baz:
    pass


# ============================================================================
# Tests
# ============================================================================


def test_collect_unresolved_edges_filters_registered() -> None:
    foo_key = TypeKey(Foo)
    bar_key = TypeKey(Bar)
    baz_key = TypeKey(Baz)

    graph = DependencyGraph()
    graph = graph.add_edge(foo_key, bar_key)
    graph = graph.add_edge(foo_key, baz_key)
    graph = graph.with_registration(
        foo_key, Registration(factory=Foo, scope=Scope.SINGLETON, version=0)
    )
    graph = graph.with_registration(
        bar_key, Registration(factory=Bar, scope=Scope.SINGLETON, version=0)
    )

    missing = collect_unresolved_edges(graph)
    assert len(missing) == 1
    assert missing[0]['dependency'].endswith('Baz')
