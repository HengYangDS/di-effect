"""Miscellaneous core tests to improve coverage."""

# ============================================================================
# Imports
# ============================================================================

import threading

import pytest

import di_effect_observability.runtime.formatters as observability_formatters
from di_effect_core.exceptions.configuration.violation import ContractError
from di_effect_core.exceptions.resolution.scope import InvalidScopeError
from di_effect_core.graph.stats import GraphStatistics
from di_effect_core.injector.global_cache import GlobalCache
from di_effect_core.injector.global_cache import clear_global_cache
from di_effect_core.injector.global_cache import get_global_cache
from di_effect_core.injector.global_cache import is_missing
from di_effect_core.injector.variants.core import Injector
from di_effect_core.keys.core import NameKey
from di_effect_core.keys.core import TypeKey
from di_effect_core.keys.description import key_metadata
from di_effect_core.keys.identity import key_canonical
from di_effect_core.keys.identity import key_display
from di_effect_core.keys.identity import key_id
from di_effect_core.keys.identity import key_kind
from di_effect_core.keys.normalize import ensure_dep_key
from di_effect_core.keys.normalize import name_key_from_path
from di_effect_core.registry.registration import Registration
from di_effect_core.registry.scope import Scope
from di_effect_core.runtime.di import di
from di_effect_core.runtime.lazy import Lazy
from di_effect_core.scope.context import ScopeContext
from di_effect_core.scope.manager import ScopeManager
from tests._json import parse_json_mapping_text

# ============================================================================
# Private Helpers
# ============================================================================


class Service:
    def __init__(self) -> None:
        self.value = "ok"


# ============================================================================
# Tests
# ============================================================================


def test_key_helpers_and_validation() -> None:
    key = NameKey(" foo . bar ")
    assert key.canonical == "foo.bar"
    assert key_display(key) == "foo.bar"
    assert key_kind(key) == "name"
    assert key_id(key).startswith("name:")
    assert key_canonical(key) == "foo.bar"
    assert key_metadata(key)["canonical"] == "foo.bar"

    path_key = name_key_from_path(["a", "b", "c"])
    assert path_key.canonical == "a.b.c"

    with pytest.raises(TypeError):
        ensure_dep_key("bad")  # type: ignore[arg-type]


def test_lazy_sync_and_call() -> None:
    lazy = Lazy(TypeKey(Service), Service)
    assert "unresolved" in repr(lazy)
    assert lazy.get().value == "ok"
    assert lazy.value == "ok"

    lazy_fn = Lazy(TypeKey(Service), lambda: lambda v: v + 1)
    assert lazy_fn(1) == 2
    assert "Lazy[Service]" in repr(lazy_fn)


@pytest.mark.asyncio
async def test_lazy_async_requires_await() -> None:
    async def create() -> object:
        return Service()

    lazy = Lazy(TypeKey(Service), create, is_async=True)
    with pytest.raises(ContractError):
        _ = lazy.value
    with pytest.raises(ContractError):
        lazy.get()

    instance = await lazy.aget()
    assert instance.value == "ok"


def test_global_cache_lifecycle() -> None:
    clear_global_cache()
    with pytest.raises(ValueError):
        GlobalCache(0, 1)
    with pytest.raises(ValueError):
        GlobalCache(1, 0)

    cache = get_global_cache(8, 60)
    cache.set("k", "v")
    assert cache.get("k") == "v"
    assert is_missing(cache.get("missing"))
    assert get_global_cache(8, 60) is cache

    with pytest.raises(ContractError):
        get_global_cache(4, 60)

    clear_global_cache()
    assert is_missing(get_global_cache(4, 60).get("k"))
    clear_global_cache()


def test_global_cache_thread_safe_initialization() -> None:
    clear_global_cache()
    barrier = threading.Barrier(2)
    results = []
    errors = []

    def worker(maxsize: int) -> None:
        try:
            barrier.wait(timeout=2)
            results.append(get_global_cache(maxsize, 60))
        except Exception as exc:
            errors.append(exc)

    t1 = threading.Thread(target=worker, args=(8,))
    t2 = threading.Thread(target=worker, args=(4,))
    t1.start()
    t2.start()
    t1.join(timeout=2)
    t2.join(timeout=2)

    assert not t1.is_alive()
    assert not t2.is_alive()
    assert len(results) == 1
    assert len(errors) == 1
    assert isinstance(errors[0], ContractError)
    clear_global_cache()


def test_formatters_output() -> None:
    stats = GraphStatistics(
        node_count=2,
        edge_count=1,
        scope_distribution={"singleton": 1, "request": 1},
        is_dag=True,
        avg_dependencies=0.5,
        max_dependencies=("id", "Service", 1),
    )
    formatter = observability_formatters.TextFormatter()
    text = formatter.format_statistics(stats)
    assert "Dependency Graph Statistics" in text

    resolution = type(
        "M",
        (),
        {
            "to_dict": lambda self: {"cache_hit_rate": 0.5},
            "resolution_time_ms": 1.0,
            "dependencies_resolved": 1,
        },
    )()
    text_metrics = formatter.format_metrics(resolution)
    assert "Resolution Performance" in text_metrics

    json_formatter = observability_formatters.JSONFormatter()

    class Dummy:
        def to_dict(self) -> object:
            return {"ok": True}

    payload = json_formatter.format(Dummy())
    assert parse_json_mapping_text(payload)["ok"] is True


def test_scope_manager_errors_and_parent_lookup() -> None:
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
    child = parent.set(NameKey("x"), 1)
    assert child.get(NameKey("x")) == 1


def test_di_global_register_and_alias() -> None:
    injector = Injector()
    di_ctx = di.use(injector)

    @di_ctx.register
    class Widget:
        pass

    di_ctx.register(NameKey("service.widget"), Widget)
    di_ctx.alias(NameKey("alias.widget"), NameKey("service.widget"))

    assert isinstance(di_ctx.resolve(Widget), Widget)
    assert isinstance(di_ctx.resolve(NameKey("alias.widget")), Widget)


def test_di_register_decorator_factory() -> None:
    injector = Injector()
    di_ctx = di.use(injector)

    @di_ctx.register()
    class Gadget:
        pass

    assert isinstance(di_ctx.resolve(Gadget), Gadget)
