"""Miscellaneous core tests to improve coverage."""

# ============================================================================
# Imports
# ============================================================================

import json
import threading

import pytest

import di_effect_observability.formatters as observability_formatters
from di_effect_core.exceptions.contract import ContractError
from di_effect_core.exceptions.scope import InvalidScopeError
from di_effect_core.graph.models import GraphStatistics
from di_effect_core.injector.core import Injector
from di_effect_core.injector.global_cache import GlobalCache
from di_effect_core.injector.global_cache import clear_global_cache
from di_effect_core.injector.global_cache import get_global_cache
from di_effect_core.injector.global_cache import is_missing
from di_effect_core.keys.core import NameKey
from di_effect_core.keys.core import TypeKey
from di_effect_core.keys.identity import key_canonical
from di_effect_core.keys.identity import key_display
from di_effect_core.keys.identity import key_id
from di_effect_core.keys.identity import key_kind
from di_effect_core.keys.metadata import key_metadata
from di_effect_core.keys.normalize import ensure_dep_key
from di_effect_core.keys.normalize import name_key_from_path
from di_effect_core.registry.registration import Registration
from di_effect_core.registry.scope import Scope
from di_effect_core.runtime.di import di
from di_effect_core.runtime.lazy import Lazy
from di_effect_core.scope.context import ScopeContext
from di_effect_core.scope.manager import ScopeManager

# ============================================================================
# Helpers
# ============================================================================


class Service:
    def __init__(self):
        self.value = 'ok'


# ============================================================================
# Tests
# ============================================================================


def test_key_helpers_and_validation():
    key = NameKey(' foo . bar ')
    assert key.canonical == 'foo.bar'
    assert key_display(key) == 'foo.bar'
    assert key_kind(key) == 'name'
    assert key_id(key).startswith('name:')
    assert key_canonical(key) == 'foo.bar'
    assert key_metadata(key)['canonical'] == 'foo.bar'

    path_key = name_key_from_path(['a', 'b', 'c'])
    assert path_key.canonical == 'a.b.c'

    with pytest.raises(TypeError):
        ensure_dep_key('bad')  # type: ignore[arg-type]


def test_lazy_sync_and_call():
    lazy = Lazy(TypeKey(Service), lambda: Service())
    assert 'unresolved' in repr(lazy)
    assert lazy.get().value == 'ok'
    assert lazy.value == 'ok'

    lazy_fn = Lazy(TypeKey(Service), lambda: lambda v: v + 1)
    assert lazy_fn(1) == 2
    assert 'Lazy[Service]' in repr(lazy_fn)


@pytest.mark.asyncio
async def test_lazy_async_requires_await():
    async def create():
        return Service()

    lazy = Lazy(TypeKey(Service), create, is_async=True)
    with pytest.raises(ContractError):
        _ = lazy.value
    with pytest.raises(ContractError):
        lazy.get()

    instance = await lazy.aget()
    assert instance.value == 'ok'


def test_global_cache_lifecycle():
    clear_global_cache()
    with pytest.raises(ValueError):
        GlobalCache(0, 1)
    with pytest.raises(ValueError):
        GlobalCache(1, 0)

    cache = get_global_cache(8, 60)
    cache.set('k', 'v')
    assert cache.get('k') == 'v'
    assert is_missing(cache.get('missing'))
    assert get_global_cache(8, 60) is cache

    with pytest.raises(ContractError):
        get_global_cache(4, 60)

    clear_global_cache()
    assert is_missing(get_global_cache(4, 60).get('k'))
    clear_global_cache()


def test_formatters_output():
    stats = GraphStatistics(
        node_count=2,
        edge_count=1,
        scope_distribution={'singleton': 1, 'request': 1},
        is_dag=True,
        avg_dependencies=0.5,
        max_dependencies=('id', 'Service', 1),
    )
    formatter = observability_formatters.TextFormatter()
    text = formatter.format_statistics(stats)
    assert 'Dependency Graph Statistics' in text

    resolution = type(
        'M',
        (),
        {
            'to_dict': lambda self: {'cache_hit_rate': 0.5},
            'resolution_time_ms': 1.0,
            'dependencies_resolved': 1,
        },
    )()
    text_metrics = formatter.format_metrics(resolution)
    assert 'Resolution Performance' in text_metrics

    json_formatter = observability_formatters.JSONFormatter()

    class Dummy:
        def to_dict(self):
            return {'ok': True}

    payload = json_formatter.format(Dummy())
    assert json.loads(payload)['ok'] is True


def test_scope_manager_errors_and_parent_lookup():
    scope = ScopeManager(0, lock=threading.Lock())
    reg = Registration(factory=Service, scope=Scope.REQUEST, version=0)
    key = TypeKey(Service)

    with pytest.raises(InvalidScopeError):
        scope.set_request_instance(key, Service())

    with pytest.raises(InvalidScopeError):
        scope.set_session_instance(key, Service())

    with ScopeManager.enter_scope():
        first = scope.get_instance(key, reg, Service)
        assert first is scope.get_request_instance(key)

    parent = ScopeContext()
    child = parent.set(NameKey('x'), 1)
    assert child.get(NameKey('x')) == 1


def test_di_global_register_and_alias():
    injector = Injector()
    di.reset()
    di.use(injector)

    @di.register
    class Widget:
        pass

    di.register(NameKey('service.widget'), lambda: Widget())
    di.alias(NameKey('alias.widget'), NameKey('service.widget'))

    assert isinstance(di.resolve(Widget), Widget)
    assert isinstance(di.resolve(NameKey('alias.widget')), Widget)
    di.reset()


def test_di_register_decorator_factory():
    injector = Injector()
    di.reset()
    di.use(injector)

    @di.register()
    class Gadget:
        pass

    assert isinstance(di.resolve(Gadget), Gadget)
    di.reset()
