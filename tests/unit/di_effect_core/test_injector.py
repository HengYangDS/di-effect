"""Tests for Injector."""

# ============================================================================
# Imports
# ============================================================================

import typing
from collections.abc import Generator
from typing import cast

import pytest

from di_effect_core.computation.core import Computation
from di_effect_core.events.envelope import EventEnvelope
from di_effect_core.exceptions.configuration.violation import ContractError
from di_effect_core.exceptions.resolution.cycle import DependencyCycleError
from di_effect_core.exceptions.resolution.missing import DependencyNotFoundError
from di_effect_core.hooks.core import HookManager
from di_effect_core.hooks.core import hookimpl
from di_effect_core.injector.config import DIConfig
from di_effect_core.injector.global_cache import clear_global_cache
from di_effect_core.injector.resolution import RESOLUTION_SET_VAR
from di_effect_core.injector.resolution import RESOLUTION_STACK_VAR
from di_effect_core.injector.resolution import resolve_lazy
from di_effect_core.injector.scopes import is_cached
from di_effect_core.injector.variants.core import Injector
from di_effect_core.keys.core import NameKey
from di_effect_core.keys.core import TypeKey
from di_effect_core.markers.injection import Inject
from di_effect_core.registry.registration import Registration
from di_effect_core.registry.scope import Scope
from di_effect_core.result.base import Result
from di_effect_core.runtime.lazy import Lazy
from di_effect_core.runtime.lazy import lazy_target
from di_effect_core.scope.manager import ScopeManager
from di_effect_core.scope.manager import current_scope_name
from di_effect_core.typing.type_hints import get_type_hints_cached

# ============================================================================
# Private Helpers
# ============================================================================


class Foo:
    pass


class Bar:
    def __init__(self, foo: Inject[Foo]) -> None:
        self.foo = foo


class LazyA:
    def __init__(self, b: Lazy[Inject[LazyB]]) -> None:
        self.b = b


class LazyB:
    def __init__(self, a: Inject[LazyA]) -> None:
        self.a = a


class NeedsPrimitive:
    def __init__(self, foo: Inject[Foo], count: int = 3) -> None:
        self.foo = foo
        self.count = count


class BadPostInit:
    def __post_init__(self) -> None:
        message = "boom"
        raise RuntimeError(message)


class BadPreDestroy:
    def __pre_destroy__(self) -> None:
        message = "boom"
        raise RuntimeError(message)


# ============================================================================
# Tests
# ============================================================================


def test_register_and_resolve_singleton() -> None:
    injector = Injector()
    injector.register(Foo, Foo, scope=Scope.SINGLETON)
    first = injector.resolve(TypeKey(Foo))
    second = injector.resolve(Foo)
    assert first is second


def test_override_resets_singleton_cache() -> None:
    injector = Injector()
    injector.register(Foo, Foo, scope=Scope.SINGLETON)
    first = injector.resolve(Foo)
    injector.register(Foo, Foo, scope=Scope.SINGLETON, override=True)
    second = injector.resolve(Foo)
    assert second is not first


def test_request_scope() -> None:
    injector = Injector()
    injector.register(Foo, Foo, scope=Scope.REQUEST)
    with injector.scope():
        first = injector.resolve(Foo)
        second = injector.resolve(Foo)
        assert first is second
    with injector.scope():
        third = injector.resolve(Foo)
        assert third is not first


def test_session_scope() -> None:
    injector = Injector()
    injector.register(Foo, Foo, scope=Scope.SESSION)
    with injector.session_scope():
        first = injector.resolve(Foo)
        second = injector.resolve(Foo)
        assert first is second
    with injector.session_scope():
        third = injector.resolve(Foo)
        assert third is not first


def test_clear_session_runs_session_teardowns() -> None:
    injector = Injector()
    log: list[str] = []

    def foo() -> Generator[Foo]:
        yield Foo()
        log.append("exit")

    injector.register(Foo, foo, scope=Scope.SESSION)

    with ScopeManager.enter_session():
        injector.resolve(Foo)
        injector.clear_session()
        assert log == ["exit"]


def test_auto_constructor_factory() -> None:
    injector = Injector()
    injector.register(Foo, Foo, scope=Scope.SINGLETON)
    injector.register(Bar)
    bar = injector.resolve(Bar)
    assert isinstance(bar, Bar)
    assert isinstance(bar.foo, Foo)


def test_circular_dependency_detection() -> None:
    injector = Injector()
    injector.register(Foo, lambda: injector.resolve(Bar))
    injector.register(Bar, lambda: injector.resolve(Foo))
    with pytest.raises(DependencyCycleError):
        injector.resolve(Foo)


def test_register_is_a_class_decorator() -> None:
    injector = Injector()

    @injector.register
    class Baz:
        pass

    assert isinstance(injector.resolve(Baz), Baz)


def test_name_key_resolution() -> None:
    injector = Injector()
    injector.register(NameKey("services.auth"), lambda: "auth")

    assert injector.resolve(NameKey("services.auth")) == "auth"


def test_alias_resolution() -> None:
    injector = Injector()
    injector.register(TypeKey(Foo), Foo)
    injector.alias(NameKey("services.foo"), TypeKey(Foo))

    assert isinstance(injector.resolve(NameKey("services.foo")), Foo)


def test_lazy_breaks_cycle() -> None:
    injector = Injector()
    injector.register(LazyA)
    injector.register(LazyB)

    a = injector.resolve(LazyA)
    assert isinstance(a, LazyA)
    b = a.b.get()
    assert isinstance(b, LazyB)
    assert isinstance(b.a, LazyA)
    assert b.a is a


def test_string_key_requires_name_key() -> None:
    injector = Injector()
    with pytest.raises(TypeError):
        cast("typing.Callable[..., object]", injector.register)("services.auth", lambda: "auth")
    with pytest.raises(TypeError):
        cast("typing.Callable[..., object]", injector.resolve)("services.auth")


def test_register_cached_requires_global_cache() -> None:
    injector = Injector()
    with pytest.raises(ContractError):
        injector.register_cached(TypeKey(Foo), Foo)


def test_register_cached_reuses_instance() -> None:
    config = DIConfig(use_global_cache=True, cache_maxsize=8, cache_ttl=60)
    injector = Injector(config=config)
    created = []

    def factory() -> object:
        created.append(True)
        return Foo()

    injector.register_cached(TypeKey(Foo), factory)
    first = injector.resolve(Foo)
    second = injector.resolve(Foo)
    assert first is second
    assert len(created) == 1


def test_injector_register_decorator_and_name_key_validation() -> None:
    injector = Injector()

    @injector.register
    class Baz:
        pass

    assert isinstance(injector.resolve(Baz), Baz)

    with pytest.raises(TypeError):
        injector.register(NameKey("services.missing"))


def test_injector_add_dependency_and_graph_property() -> None:
    injector = Injector()
    foo_key = TypeKey(Foo)
    bar_key = TypeKey(Bar)
    before = injector.dependency_graph.get_version()
    injector.add_dependency(foo_key, bar_key, lazy=True)
    after = injector.dependency_graph.get_version()
    assert after > before


def test_injector_resolve_missing_dependency() -> None:
    injector = Injector()
    with pytest.raises(DependencyNotFoundError):
        injector.resolve(Foo)


def test_injector_resolve_with_metrics_to_dict() -> None:
    injector = Injector()
    injector.register(Foo, Foo, scope=Scope.SINGLETON)
    instance, metrics = injector.resolve_with_metrics(Foo)
    assert isinstance(instance, Foo)
    payload = metrics.to_dict()
    assert payload["cache_hits"] == 1
    assert payload["cache_hit_rate"] == 1.0


def test_injector_hook_context_path_uses_display() -> None:
    calls = []

    class Plugin:
        @hookimpl
        def on_event(self, event: EventEnvelope) -> None:
            if event.name == "di.resolve.start":
                calls.append(event.payload.get("path"))

    hooks = HookManager()
    hooks.register(Plugin())
    injector = Injector(hooks=hooks)
    injector.register(Foo, Foo, scope=Scope.SINGLETON)
    injector.resolve(Foo)

    assert calls
    assert calls[-1] == ["Foo"]


def test_injector_run_with_hooks_emits_computation_events() -> None:
    calls = []

    class Plugin:
        @hookimpl
        def on_event(self, event: EventEnvelope) -> None:
            if event.name in ("di.computation.start", "di.computation.end"):
                calls.append(event.name)

    hooks = HookManager()
    hooks.register(Plugin())
    injector = Injector(hooks=hooks)
    injector.register(Foo, Foo)

    def compute(foo: Inject[Foo]) -> Result[Exception, int]:
        return Result.success(1)

    injector.run(compute)
    assert "di.computation.start" in calls
    assert "di.computation.end" in calls


def test_injector_run_with_hooks_emits_plan_events() -> None:
    calls = []

    class Plugin:
        @hookimpl
        def on_event(self, event: EventEnvelope) -> None:
            if event.name in ("di.plan.compile", "di.plan.run"):
                calls.append(event)

    hooks = HookManager()
    hooks.register(Plugin())
    injector = Injector(config=DIConfig(auto_compile=True, compile_threshold=1), hooks=hooks)
    injector.register(Foo, Foo)

    def compute(foo: Inject[Foo]) -> Result[Exception, int]:
        return Result.success(1)

    comp = Computation.from_function(compute)
    injector.run(comp)
    injector.run(comp)

    names = [event.name for event in calls]
    assert "di.plan.compile" in names
    assert "di.plan.run" in names
    plan_events = [event for event in calls if event.name == "di.plan.run"]
    assert plan_events
    assert plan_events[0].payload.get("plan_id")


def test_scope_events_include_scope_id() -> None:
    calls = []

    class Service:
        pass

    class Plugin:
        @hookimpl
        def on_event(self, event: EventEnvelope) -> None:
            calls.append(event)

    hooks = HookManager()
    hooks.register(Plugin())
    injector = Injector(hooks=hooks)
    injector.register(Service, Service)

    with injector.scope():
        injector.resolve(Service)

    scope_events = [event for event in calls if event.name.startswith("di.scope.")]
    dep_events = [event for event in calls if event.name.startswith("di.resolve.")]
    assert scope_events
    assert dep_events
    scope_id = scope_events[0].context.get("scope_id")
    assert scope_id
    assert all(event.context.get("scope_id") == scope_id for event in scope_events + dep_events)


def test_injector_resolve_all_with_overrides() -> None:
    injector = Injector()
    injector.register(Foo, Foo, scope=Scope.SINGLETON)
    override = Foo()
    resolved = injector.resolve_all({"foo": Foo}, overrides={"foo": override})
    assert resolved["foo"] is override


def test_injector_compiles_plan_and_uses_overrides() -> None:
    config = DIConfig(auto_compile=True, compile_threshold=1)
    injector = Injector(config=config)
    injector.register(Foo, Foo)

    def compute(foo: Inject[Foo]) -> Result[Exception, int]:
        return Result.success(1 if isinstance(foo, Foo) else 0)

    comp = Computation.from_function(compute)
    assert injector.run(comp).unwrap() == 1

    override = Foo()
    assert injector.run(comp, foo=override).unwrap() == 1
    assert injector.run(comp).unwrap() == 1


def test_injector_run_with_metrics_compilation_and_cache_hits() -> None:
    config = DIConfig(auto_compile=True, compile_threshold=1)
    injector = Injector(config=config)
    injector.register(Foo, Foo, scope=Scope.SINGLETON)

    def compute(foo: Inject[Foo]) -> Result[Exception, int]:
        return Result.success(1 if isinstance(foo, Foo) else 0)

    comp = Computation.from_function(compute)
    result, metrics = injector.run_with_metrics(comp)
    assert result.unwrap() == 1
    assert metrics.dependencies_resolved == 1
    assert metrics.cache_misses == 1
    first_compile_ms = metrics.compilation_time_ms

    result, metrics = injector.run_with_metrics(comp)
    assert result.unwrap() == 1
    assert metrics.cache_hits == 1
    assert metrics.compilation_time_ms == first_compile_ms


def test_injector_run_with_metrics_skips_overrides() -> None:
    injector = Injector(config=DIConfig(auto_compile=False))
    injector.register(Foo, Foo, scope=Scope.SINGLETON)

    def compute(foo: Inject[Foo]) -> Result[Exception, int]:
        return Result.success(1)

    comp = Computation.from_function(compute)
    override = Foo()
    result, metrics = injector.run_with_metrics(comp, foo=override)
    assert result.unwrap() == 1
    assert metrics.dependencies_resolved == 0
    assert metrics.cache_hits == 0
    assert metrics.cache_misses == 0


def test_injector_run_with_metrics_accepts_function() -> None:
    injector = Injector()
    injector.register(Foo, Foo, scope=Scope.SINGLETON)

    def compute(foo: Inject[Foo]) -> Result[Exception, int]:
        return Result.success(1)

    result, _metrics = injector.run_with_metrics(compute)
    assert result.unwrap() == 1


def test_injector_debug_diagnostics_include_report_and_graph() -> None:
    injector = Injector(config=DIConfig(diagnostics_level="debug"))

    def compute(value: int) -> Result[Exception, int]:
        return Result.success(value)

    with pytest.raises(ContractError) as excinfo:
        injector.run(compute)

    diagnostics = excinfo.value.context.get("diagnostics")
    assert diagnostics is not None
    assert diagnostics["report"]["ok"] is False
    assert "graph" in diagnostics


def test_injector_build_ctor_factory_skips_primitives() -> None:
    injector = Injector()
    injector.register(Foo, Foo)
    injector.register(NeedsPrimitive)
    instance = injector.resolve(NeedsPrimitive)
    assert isinstance(instance, NeedsPrimitive)
    assert isinstance(instance.foo, Foo)
    assert instance.count == 3


def test_injector_post_init_and_shutdown_errors() -> None:
    injector = Injector()
    injector.register(BadPostInit, BadPostInit)
    with pytest.raises(ContractError):
        injector.resolve(BadPostInit)

    injector.register(BadPreDestroy, BadPreDestroy, override=True)
    injector.resolve(BadPreDestroy)
    with pytest.raises(ContractError):
        injector.shutdown()


def test_injector_resolve_dependency_invalid_type() -> None:
    injector = Injector()
    with pytest.raises(TypeError):
        injector._resolver.resolve_dependency(object())


def test_injector_current_scope_name() -> None:
    assert current_scope_name() == "global"
    with ScopeManager.enter_scope():
        assert current_scope_name() == "request"
    with ScopeManager.enter_session():
        assert current_scope_name() == "session"


def test_injector_is_cached_for_scopes() -> None:
    scope = ScopeManager(0)
    key = TypeKey(Foo)
    reg_singleton = Registration(factory=Foo, scope=Scope.SINGLETON, version=0)
    reg_request = Registration(factory=Foo, scope=Scope.REQUEST, version=0)
    reg_session = Registration(factory=Foo, scope=Scope.SESSION, version=0)

    assert is_cached(scope, key, None) is False

    scope.get_instance(key, reg_singleton, Foo)
    assert is_cached(scope, key, reg_singleton)

    with ScopeManager.enter_scope():
        ScopeManager.set_request_instance(key, Foo())
        assert is_cached(scope, key, reg_request)
    with ScopeManager.enter_scope():
        ScopeManager.set_request_instance(key, None)
        assert is_cached(scope, key, reg_request)

    with ScopeManager.enter_session():
        ScopeManager.set_session_instance(key, Foo())
        assert is_cached(scope, key, reg_session)
    with ScopeManager.enter_session():
        ScopeManager.set_session_instance(key, None)
        assert is_cached(scope, key, reg_session)


def test_injector_is_cached_requires_active_scope() -> None:
    scope = ScopeManager(0)
    key = TypeKey(Foo)
    reg_request = Registration(factory=Foo, scope=Scope.REQUEST, version=0)
    reg_session = Registration(factory=Foo, scope=Scope.SESSION, version=0)

    assert is_cached(scope, key, reg_request) is False
    assert is_cached(scope, key, reg_session) is False


def test_injector_register_decorator_with_parentheses() -> None:
    injector = Injector()

    @injector.register()
    class Baz:
        pass

    assert isinstance(injector.resolve(Baz), Baz)


def test_injector_register_missing_registration_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    injector = Injector()

    def noop_register(*_args: object, **_kwargs: object) -> None:
        return None

    def none_get(*_args: object, **_kwargs: object) -> None:
        return None

    monkeypatch.setattr(injector.registry, "register", noop_register)
    monkeypatch.setattr(injector.registry, "get", none_get)

    with pytest.raises(DependencyNotFoundError):
        injector.register(TypeKey(Foo), Foo)


def test_injector_resolve_dependency_with_name_key() -> None:
    injector = Injector()
    injector.register(NameKey("service.foo"), lambda: "ok")
    assert injector._resolver.resolve_dependency(NameKey("service.foo")) == "ok"


def test_injector_build_ctor_factory_skips_unannotated() -> None:
    injector = Injector()

    class NeedsHintless:
        def __init__(self, foo: Inject[Foo], bar: object) -> None:
            self.foo = foo
            self.bar = bar

    _, dep = injector._registry_ops.build_ctor_factory(NeedsHintless)
    assert "foo" in dep
    assert "bar" not in dep


def test_injector_build_ctor_factory_skips_inject_without_target() -> None:
    injector = Injector()

    class NeedsUnknown:
        def __init__(self, foo: Inject) -> None:
            self.foo = foo

    _, dep = injector._registry_ops.build_ctor_factory(NeedsUnknown)
    assert dict(dep.items()) == {}


def test_injector_lazy_target_variants() -> None:
    class EmptyLazy:
        __origin__ = Lazy
        __args__ = ()

    assert lazy_target(Lazy) is None
    assert lazy_target(EmptyLazy) is None


def test_injector_resolve_lazy_detects_cycle() -> None:
    injector = Injector()
    target_key = TypeKey(Foo)
    stack_token = RESOLUTION_STACK_VAR.set((target_key,))
    set_token = RESOLUTION_SET_VAR.set(frozenset({target_key}))
    try:
        with pytest.raises(DependencyCycleError):
            resolve_lazy(injector, target_key)
    finally:
        RESOLUTION_SET_VAR.reset(set_token)
        RESOLUTION_STACK_VAR.reset(stack_token)


def test_injector_shutdown_no_singletons() -> None:
    injector = Injector()
    injector.shutdown()


def test_injector_shutdown_skips_missing_pre_destroy() -> None:
    class Plain:
        pass

    injector = Injector()
    injector.register(Plain, Plain)
    injector.resolve(Plain)
    injector.shutdown()


def test_injector_is_cached_transient_scope() -> None:
    scope = ScopeManager(0)
    key = TypeKey(Foo)
    reg_transient = Registration(factory=Foo, scope=Scope.TRANSIENT, version=0)
    assert is_cached(scope, key, reg_transient) is False


def test_typing_get_type_hints_of_an_unannotated_callable_is_empty() -> None:
    assert get_type_hints_cached(lambda: None) == {}


def test_typing_get_type_hints_resolves_a_local_forward_ref() -> None:
    class LocalService:
        def handler(self: LocalService, value: int) -> str:
            return str(value)

    hints = get_type_hints_cached(LocalService.handler)

    assert hints == {"self": LocalService, "value": int, "return": str}


def test_typing_get_type_hints_falls_back_to_strings_for_a_type_checking_import() -> None:
    if typing.TYPE_CHECKING:
        from decimal import Decimal

    def handler(value: Decimal) -> int:
        return 0

    hints = get_type_hints_cached(handler)

    assert hints == {"value": "Decimal", "return": "int"}


def test_global_cache_key_holds_no_scope() -> None:
    clear_global_cache()
    injector = Injector(config=DIConfig(use_global_cache=True))
    keys: list[object] = []
    cache = injector._global_cache
    assert cache is not None
    original_set = cache.set

    def recording_set(key: object, value: object) -> None:
        keys.append(key)
        original_set(key, value)

    cache.set = recording_set  # type: ignore[method-assign]
    try:
        injector.register_cached(Foo, Foo, cache_key=lambda: "tenant-a")
        injector.resolve(Foo)
    finally:
        cache.set = original_set  # type: ignore[method-assign]
        clear_global_cache()

    assert len(keys) == 1
    assert isinstance(keys[0], tuple)
    assert Scope.TRANSIENT.value not in keys[0]
    assert keys[0][-1] == "tenant-a"
