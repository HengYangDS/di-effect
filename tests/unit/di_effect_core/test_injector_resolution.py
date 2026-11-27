"""Tests for ``di_effect_core.injector.resolution``."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_core.injector.resolution as resolution
from di_effect_core.exceptions.configuration.violation import ContractError
from di_effect_core.graph.core import DependencyGraph
from di_effect_core.injector.resolution import collect_unresolved_edges
from di_effect_core.injector.variants.asyncio import AsyncInjector
from di_effect_core.injector.variants.core import Injector
from di_effect_core.injector.variants.threading import ThreadSafeInjector
from di_effect_core.keys.core import TypeKey
from di_effect_core.registry.core import Registry
from di_effect_core.registry.registration import Registration
from di_effect_core.registry.scope import Scope
from di_effect_core.scope.manager import ScopeManager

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
    assert missing[0]["dependency"].endswith("Baz")


@pytest.mark.parametrize("injector_type", [Injector, ThreadSafeInjector, AsyncInjector])
def test_resolution_registry_keeps_scope_version_until_release(
    injector_type: type[Injector | ThreadSafeInjector | AsyncInjector],
) -> None:
    injector = injector_type()
    key = TypeKey(Foo)
    injector.register(key, Foo)
    snapshot = resolution.resolution_registry(injector)
    original = snapshot.get(key)

    injector.registry.register(key, Bar, override=True)

    assert resolution.resolution_registry(injector) is snapshot
    assert snapshot.get(key) is original
    assert injector.registry.get(key) is not original
    injector.shutdown()
    with pytest.raises(ContractError, match="released"):
        resolution.resolution_registry(injector)


def test_resolution_registry_preserves_explicitly_unbound_scope_fallback() -> None:
    registry = Registry()
    scope = ScopeManager(0)
    context = Injector(registry=registry)
    context._scope = scope

    assert resolution.resolution_registry(context) is registry
    scope.release()
    with pytest.raises(ContractError, match="released"):
        resolution.resolution_registry(context)
