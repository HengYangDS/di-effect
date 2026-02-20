"""Tests for Injector."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_core.computation.core import Computation
from di_effect_core.events.envelope import EventEnvelope
from di_effect_core.exceptions.contract import ContractError
from di_effect_core.exceptions.cycle import DependencyCycleError
from di_effect_core.exceptions.missing import DependencyNotFoundError
from di_effect_core.hooks.core import HookManager
from di_effect_core.hooks.core import hookimpl
from di_effect_core.injector.config import DIConfig
from di_effect_core.injector.config import ResourceLimits
from di_effect_core.injector.core import Injector
from di_effect_core.injector.resolution import _resolution_set
from di_effect_core.injector.resolution import _resolution_stack
from di_effect_core.injector.resolution import _resolve_lazy
from di_effect_core.injector.resolution import typing_get_type_hints
from di_effect_core.injector.scopes import _is_cached
from di_effect_core.keys.core import NameKey
from di_effect_core.keys.core import TypeKey
from di_effect_core.markers.injection import Inject
from di_effect_core.markers.injection import Param
from di_effect_core.registry.registration import Registration
from di_effect_core.registry.scope import Scope
from di_effect_core.result.base import Result
from di_effect_core.runtime.di import di
from di_effect_core.runtime.lazy import Lazy
from di_effect_core.runtime.lazy import lazy_target
from di_effect_core.scope.manager import ScopeManager
from di_effect_core.scope.manager import current_scope_name

# ============================================================================
# Helpers
# ============================================================================


class Foo:
    pass


class Bar:
    def __init__(self, foo: Inject[Foo]):
        self.foo = foo


class LazyA:
    def __init__(self, b: 'Lazy[Inject[LazyB]]'):
        self.b = b


class LazyB:
    def __init__(self, a: Inject[LazyA]):
        self.a = a


class NeedsPrimitive:
    def __init__(self, foo: Inject[Foo], count: Param[int] = 3):
        self.foo = foo
        self.count = count


class BadPostInit:
    def __post_init__(self):
        raise RuntimeError('boom')


class BadPreDestroy:
    def __pre_destroy__(self):
        raise RuntimeError('boom')


# ============================================================================
# Tests
# ============================================================================


def test_register_and_resolve_singleton():
    injector = Injector()
    injector.register(Foo, Foo, scope=Scope.SINGLETON)
    first = injector.resolve(TypeKey(Foo))
    second = injector.resolve(Foo)
    assert first is second


def test_override_resets_singleton_cache():
    injector = Injector()
    injector.register(Foo, Foo, scope=Scope.SINGLETON)
    first = injector.resolve(Foo)
    injector.register(Foo, Foo, scope=Scope.SINGLETON, override=True)
    second = injector.resolve(Foo)
    assert second is not first


def test_request_scope():
    injector = Injector()
    injector.register(Foo, Foo, scope=Scope.REQUEST)
    with injector.scope():
        first = injector.resolve(Foo)
        second = injector.resolve(Foo)
        assert first is second
    with injector.scope():
        third = injector.resolve(Foo)
        assert third is not first


def test_session_scope():
    injector = Injector()
    injector.register(Foo, Foo, scope=Scope.SESSION)
    with injector.session_scope():
        first = injector.resolve(Foo)
        second = injector.resolve(Foo)
        assert first is second
    with injector.session_scope():
        third = injector.resolve(Foo)
        assert third is not first


def test_tenant_scope_alias_and_clear_session():
    injector = Injector()
    injector.register(Foo, Foo, scope=Scope.SESSION)
    with injector.tenant_scope():
        first = injector.resolve(Foo)

    with injector.session_scope():
        second = injector.resolve(Foo)
    assert second is not first

    class Closable:
        def __init__(self):
            self.closed = False

        def close(self):
            self.closed = True

    with ScopeManager.enter_session():
        instance = Closable()
        ScopeManager.set_session_instance(NameKey('session'), instance)
        injector.clear_session()
        assert instance.closed is True


def test_auto_constructor_factory():
    injector = Injector()
    injector.register(Foo, Foo, scope=Scope.SINGLETON)
    injector.register(Bar)
    bar = injector.resolve(Bar)
    assert isinstance(bar.foo, Foo)


def test_circular_dependency_detection():
    injector = Injector()
    injector.register(Foo, lambda: injector.resolve(Bar))
    injector.register(Bar, lambda: injector.resolve(Foo))
    with pytest.raises(DependencyCycleError):
        injector.resolve(Foo)


def test_di_register_uses_bound_injector():
    injector = Injector()
    di_ctx = di.use(injector)

    @di_ctx.register
    class Baz:
        pass

    assert isinstance(injector.resolve(Baz), Baz)


def test_name_key_resolution():
    injector = Injector()
    injector.register(NameKey('services.auth'), lambda: 'auth')

    assert injector.resolve(NameKey('services.auth')) == 'auth'


def test_alias_resolution():
    injector = Injector()
    injector.register(TypeKey(Foo), Foo)
    injector.alias(NameKey('services.foo'), TypeKey(Foo))

    assert isinstance(injector.resolve(NameKey('services.foo')), Foo)


def test_lazy_breaks_cycle():
    injector = Injector()
    injector.register(LazyA)
    injector.register(LazyB)

    a = injector.resolve(LazyA)
    b = a.b.get()
    assert b.a is a


def test_string_key_requires_name_key():
    injector = Injector()
    with pytest.raises(TypeError):
        injector.register('services.auth', lambda: 'auth')  # type: ignore[arg-type]
    with pytest.raises(TypeError):
        injector.resolve('services.auth')  # type: ignore[arg-type]


def test_register_cached_requires_global_cache():
    injector = Injector()
    with pytest.raises(ContractError):
        injector.register_cached(TypeKey(Foo), Foo)


def test_register_cached_reuses_instance():
    config = DIConfig(use_global_cache=True, cache_maxsize=8, cache_ttl=60)
    injector = Injector(config=config)
    created = []

    def factory():
        created.append(True)
        return Foo()

    injector.register_cached(TypeKey(Foo), factory)
    first = injector.resolve(Foo)
    second = injector.resolve(Foo)
    assert first is second
    assert len(created) == 1


def test_injector_register_decorator_and_name_key_validation():
    injector = Injector()

    @injector.register
    class Baz:
        pass

    assert isinstance(injector.resolve(Baz), Baz)

    with pytest.raises(TypeError):
        injector.register(NameKey('services.missing'))


def test_injector_add_dependency_and_graph_property():
    injector = Injector()
    foo_key = TypeKey(Foo)
    bar_key = TypeKey(Bar)
    before = injector.dependency_graph.get_version()
    injector.add_dependency(foo_key, bar_key, lazy=True)
    after = injector.dependency_graph.get_version()
    assert after > before


def test_injector_resolve_missing_dependency():
    injector = Injector()
    with pytest.raises(DependencyNotFoundError):
        injector.resolve(Foo)


def test_injector_resolve_with_metrics_to_dict():
    injector = Injector()
    injector.register(Foo, Foo, scope=Scope.SINGLETON)
    instance, metrics = injector.resolve_with_metrics(Foo)
    assert isinstance(instance, Foo)
    payload = metrics.to_dict()
    assert payload['cache_hits'] == 1
    assert payload['cache_hit_rate'] == 1.0


def test_injector_hook_context_path_uses_display():
    calls = []

    class Plugin:
        @hookimpl
        def on_event(self, event: EventEnvelope):
            if event.name == 'di.resolve.start':
                calls.append(event.payload.get('path'))

    hooks = HookManager()
    hooks.register(Plugin())
    injector = Injector(hooks=hooks)
    injector.register(Foo, Foo, scope=Scope.SINGLETON)
    injector.resolve(Foo)

    assert calls
    assert calls[-1] == ['Foo']


def test_injector_run_with_hooks_emits_computation_events():
    calls = []

    class Plugin:
        @hookimpl
        def on_event(self, event: EventEnvelope):
            if event.name in ('di.computation.start', 'di.computation.end'):
                calls.append(event.name)

    hooks = HookManager()
    hooks.register(Plugin())
    injector = Injector(hooks=hooks)
    injector.register(Foo, Foo)

    def compute(foo: Inject[Foo]) -> Result[Exception, int]:
        return Result.success(1)

    injector.run(compute)
    assert 'di.computation.start' in calls
    assert 'di.computation.end' in calls


def test_injector_run_with_hooks_emits_plan_events():
    calls = []

    class Plugin:
        @hookimpl
        def on_event(self, event: EventEnvelope):
            if event.name in ('di.plan.compile', 'di.plan.run'):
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
    assert 'di.plan.compile' in names
    assert 'di.plan.run' in names
    plan_events = [event for event in calls if event.name == 'di.plan.run']
    assert plan_events
    assert plan_events[0].payload.get('plan_id')


def test_scope_events_include_scope_id():
    calls = []

    class Service:
        pass

    class Plugin:
        @hookimpl
        def on_event(self, event: EventEnvelope):
            calls.append(event)

    hooks = HookManager()
    hooks.register(Plugin())
    injector = Injector(hooks=hooks)
    injector.register(Service, Service)

    with injector.scope():
        injector.resolve(Service)

    scope_events = [event for event in calls if event.name.startswith('di.scope.')]
    dep_events = [event for event in calls if event.name.startswith('di.resolve.')]
    assert scope_events
    assert dep_events
    scope_id = scope_events[0].context.get('scope_id')
    assert scope_id
    assert all(event.context.get('scope_id') == scope_id for event in scope_events + dep_events)


def test_injector_resolve_all_with_overrides():
    injector = Injector()
    injector.register(Foo, Foo, scope=Scope.SINGLETON)
    override = Foo()
    resolved = injector.resolve_all({'foo': Foo}, overrides={'foo': override})
    assert resolved['foo'] is override


def test_injector_compiles_plan_and_uses_overrides():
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


def test_injector_run_with_metrics_compilation_and_cache_hits():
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


def test_injector_run_with_metrics_skips_overrides():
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


def test_injector_run_with_metrics_accepts_function():
    injector = Injector()
    injector.register(Foo, Foo, scope=Scope.SINGLETON)

    def compute(foo: Inject[Foo]) -> Result[Exception, int]:
        return Result.success(1)

    result, _metrics = injector.run_with_metrics(compute)
    assert result.unwrap() == 1


def test_injector_debug_diagnostics_include_report_and_graph():
    injector = Injector(config=DIConfig(diagnostics_level='debug'))

    def compute(value: int) -> Result[Exception, int]:
        return Result.success(value)

    with pytest.raises(ContractError) as excinfo:
        injector.run(compute)

    diagnostics = excinfo.value.context.get('diagnostics')
    assert diagnostics is not None
    assert diagnostics['report']['ok'] is False
    assert 'graph' in diagnostics


def test_injector_compile_cache_size_requires_positive():
    with pytest.raises(ValueError):
        Injector(config=DIConfig(compile_cache_size=0))


@pytest.mark.parametrize(
    ('limits', 'message'),
    [
        (ResourceLimits(max_resolution_depth=0), 'max_resolution_depth'),
        (ResourceLimits(max_graph_size=0), 'max_graph_size'),
        (ResourceLimits(max_singletons=0), 'max_singletons'),
        (ResourceLimits(resolution_timeout_ms=0), 'resolution_timeout_ms'),
        (ResourceLimits(factory_timeout_ms=0), 'factory_timeout_ms'),
    ],
)
def test_injector_limits_require_positive(limits, message):
    with pytest.raises(ValueError, match=message):
        Injector(config=DIConfig(limits=limits))


def test_injector_plan_cache_eviction_lru():
    config = DIConfig(auto_compile=True, compile_threshold=1, compile_cache_size=1)
    injector = Injector(config=config)
    injector.register(Foo, Foo)

    def compute_a(foo: Inject[Foo]) -> Result[Exception, int]:
        return Result.success(1)

    def compute_b(foo: Inject[Foo]) -> Result[Exception, int]:
        return Result.success(2)

    comp_a = Computation.from_function(compute_a)
    comp_b = Computation.from_function(compute_b)

    injector.run(comp_a)
    assert injector._plan_cache.stats().size == 1
    assert injector._executor.comp_cache_key(comp_a) in injector._plan_cache._cache

    injector.run(comp_b)
    stats = injector._plan_cache.stats()
    assert stats.size == 1
    assert stats.evictions == 1
    assert injector._executor.comp_cache_key(comp_b) in injector._plan_cache._cache


def test_injector_plan_cache_shared_across_instances():
    config = DIConfig(
        auto_compile=True, compile_threshold=1, compile_cache_size=2, share_plan_cache=True
    )
    injector_a = Injector(config=config)
    injector_b = Injector(config=config)
    injector_a.register(Foo, Foo)
    injector_b.register(Foo, Foo)

    def compute(foo: Inject[Foo]) -> Result[Exception, int]:
        return Result.success(1)

    comp = Computation.from_function(compute)
    injector_a.run(comp)
    injector_a.run(comp)

    stats_before = injector_b.plan_cache_stats()
    injector_b.run(comp)
    stats_after = injector_b.plan_cache_stats()
    assert stats_after.hits >= stats_before.hits


def test_injector_plan_cache_clear_resets_stats():
    config = DIConfig(auto_compile=True, compile_threshold=1, compile_cache_size=2)
    injector = Injector(config=config)
    injector.register(Foo, Foo)

    def compute(foo: Inject[Foo]) -> Result[Exception, int]:
        return Result.success(1)

    comp = Computation.from_function(compute)
    injector.run(comp)
    assert injector.plan_cache_stats().size == 1

    injector.plan_cache_clear()
    stats = injector.plan_cache_stats()
    assert stats.size == 0
    assert stats.hits == 0
    assert stats.misses == 0
    assert stats.evictions == 0


def test_injector_plan_cache_snapshot_includes_plan_id():
    config = DIConfig(auto_compile=True, compile_threshold=1)
    injector = Injector(config=config)
    injector.register(Foo, Foo)

    def compute(foo: Inject[Foo]) -> Result[Exception, int]:
        return Result.success(1)

    comp = Computation.from_function(compute)
    injector.run(comp)
    injector.run(comp)

    snapshot = injector.plan_cache_snapshot()
    assert snapshot['schema_version']
    assert snapshot['policy'] == 'valid'
    assert snapshot['auto_prune'] is False
    assert snapshot['plan_cache']['size'] == 1
    entry = snapshot['plans'][0]
    assert entry['plan_id']
    assert entry['valid'] is True
    assert entry['compile_ms'] >= 0.0
    assert entry['compiled_at'] is not None
    assert entry['uses'] >= 1


def test_injector_plan_cache_prune_invalid():
    config = DIConfig(auto_compile=True, compile_threshold=1)
    injector = Injector(config=config)
    injector.register(Foo, Foo)

    def compute(foo: Inject[Foo]) -> Result[Exception, int]:
        return Result.success(1)

    comp = Computation.from_function(compute)
    injector.run(comp)
    injector.run(comp)
    assert injector.plan_cache_stats().size == 1

    injector.register(Foo, Foo, override=True)
    result = injector.plan_cache_prune()
    assert result['removed'] == 1
    assert result['mode'] == 'valid'
    assert injector.plan_cache_stats().size == 0


def test_injector_plan_cache_prune_strict_removes_version_mismatch():
    config = DIConfig(auto_compile=True, compile_threshold=1)
    injector = Injector(config=config)
    injector.register(Foo, Foo)

    def compute(foo: Inject[Foo]) -> Result[Exception, int]:
        return Result.success(1)

    comp = Computation.from_function(compute)
    injector.run(comp)
    injector.run(comp)
    assert injector.plan_cache_stats().size == 1

    class Unused:
        pass

    injector.register(Unused, Unused)
    result = injector.plan_cache_prune()
    assert result['removed'] == 0
    assert injector.plan_cache_stats().size == 1

    result = injector.plan_cache_prune(strict=True)
    assert result['removed'] == 1
    assert result['mode'] == 'compatible'
    assert injector.plan_cache_stats().size == 0


def test_injector_plan_cache_prune_uses_policy():
    config = DIConfig(auto_compile=True, compile_threshold=1, plan_cache_policy='compatible')
    injector = Injector(config=config)
    injector.register(Foo, Foo)

    def compute(foo: Inject[Foo]) -> Result[Exception, int]:
        return Result.success(1)

    comp = Computation.from_function(compute)
    injector.run(comp)
    injector.run(comp)
    assert injector.plan_cache_stats().size == 1

    injector.register(Bar, Bar, scope=Scope.SINGLETON)
    result = injector.plan_cache_prune()
    assert result['mode'] == 'compatible'
    assert result['removed'] == 1
    assert injector.plan_cache_stats().size == 0


def test_injector_plan_cache_auto_prune_snapshot():
    config = DIConfig(
        auto_compile=True,
        compile_threshold=1,
        plan_cache_auto_prune=True,
    )
    injector = Injector(config=config)
    injector.register(Foo, Foo)

    def compute(foo: Inject[Foo]) -> Result[Exception, int]:
        return Result.success(1)

    comp = Computation.from_function(compute)
    injector.run(comp)
    injector.run(comp)
    assert injector.plan_cache_stats().size == 1

    injector.register(Foo, Foo, override=True)
    snapshot = injector.plan_cache_snapshot()
    assert snapshot['pruned']['removed'] == 1
    assert snapshot['plan_cache']['size'] == 0


def test_injector_compiled_plan_uses_precompiled_resolver(monkeypatch):
    config = DIConfig(auto_compile=True, compile_threshold=1)
    injector = Injector(config=config)

    class SimpleA:
        pass

    class SimpleB:
        pass

    injector.register(SimpleA, SimpleA)
    injector.register(SimpleB, SimpleB)

    def compute(a: Inject[SimpleA], b: Inject[SimpleB]) -> Result[Exception, int]:
        return Result.success(1)

    comp = Computation.from_function(compute)
    injector.run(comp)

    def _fail(*_args, **_kwargs):
        raise AssertionError('Expected precompiled resolver path')

    import di_effect_core.injector.plan_ops.execute as plan_execute

    monkeypatch.setattr(plan_execute, 'resolve_dependency', _fail)
    result = injector.run(comp)
    assert result.unwrap() == 1


def test_injector_compiled_plan_falls_back_for_lazy_dependency():
    config = DIConfig(auto_compile=True, compile_threshold=1)
    injector = Injector(config=config)
    injector.register(Foo, Foo)

    def compute(foo: Lazy[Inject[Foo]]) -> Result[Exception, int]:
        assert isinstance(foo, Lazy)
        return Result.success(1)

    comp = Computation.from_function(compute)
    injector.run(comp)
    result = injector.run(comp)
    assert result.unwrap() == 1


def test_injector_compile_marks_missing_registration():
    injector = Injector()

    def compute(foo: Inject[Foo]) -> Result[Exception, int]:
        return Result.success(1)

    comp = Computation.from_function(compute)
    plan = injector.compile_spec(comp)
    dep = plan.dependencies[0]
    assert dep.dep_key is None
    assert dep.reg is None


def test_injector_compile_spec_accepts_callable_and_run_plan():
    injector = Injector()
    injector.register(Foo, Foo)

    def compute(foo: Inject[Foo]) -> Result[Exception, int]:
        return Result.success(7)

    plan = injector.compile_spec(compute)
    result = injector.run_plan(plan)
    assert result.unwrap() == 7


def test_injector_resolve_precompiled_detects_cycle():
    injector = Injector()
    injector.register(Foo, Foo)
    key = TypeKey(Foo)
    reg = injector.registry.get(key, resolve_alias=False)
    token = _resolution_stack.set((key,))
    try:
        with pytest.raises(DependencyCycleError):
            injector._resolver.resolve_precompiled(key, reg)
    finally:
        _resolution_stack.reset(token)


def test_injector_resolve_precompiled_calls_error_hook():
    injector = Injector()

    class Broken:
        pass

    def factory():
        raise RuntimeError('boom')

    injector.register(Broken, factory)
    key = TypeKey(Broken)
    reg = injector.registry.get(key, resolve_alias=False)

    with pytest.raises(RuntimeError):
        injector._resolver.resolve_precompiled(key, reg)


def test_injector_resolve_precompiled_calls_error_hook_with_listeners():
    calls = []

    class Plugin:
        @hookimpl
        def on_event(self, event: EventEnvelope):
            if event.name == 'di.resolve.error':
                calls.append(event.name)

    hooks = HookManager()
    hooks.register(Plugin())
    injector = Injector(hooks=hooks)

    class BrokenWithHooks:
        pass

    def factory():
        raise RuntimeError('boom')

    injector.register(BrokenWithHooks, factory)
    key = TypeKey(BrokenWithHooks)
    reg = injector.registry.get(key, resolve_alias=False)

    with pytest.raises(RuntimeError):
        injector._resolver.resolve_precompiled(key, reg)

    assert calls


def test_injector_plan_cache_shared_size_mismatch_raises(monkeypatch):
    import di_effect_core.injector.plan_cache.core as plan_cache_module

    monkeypatch.setattr(plan_cache_module, '_PLAN_CACHE_STATE', plan_cache_module._PlanCacheState())

    config_a = DIConfig(
        auto_compile=True, compile_threshold=1, compile_cache_size=2, share_plan_cache=True
    )
    config_b = DIConfig(
        auto_compile=True, compile_threshold=1, compile_cache_size=3, share_plan_cache=True
    )

    Injector(config=config_a)
    with pytest.raises(ContractError):
        Injector(config=config_b)


def test_injector_plan_cache_stats_to_dict():
    config = DIConfig(auto_compile=True, compile_threshold=1)
    injector = Injector(config=config)
    injector.register(Foo, Foo)

    def compute(foo: Inject[Foo]) -> Result[Exception, int]:
        return Result.success(1)

    comp = Computation.from_function(compute)
    injector.run(comp)
    injector.run(comp)

    stats = injector.plan_cache_stats()
    payload = stats.to_dict()
    assert payload['maxsize'] == stats.maxsize
    assert payload['size'] == stats.size


def test_injector_build_ctor_factory_skips_primitives():
    injector = Injector()
    injector.register(Foo, Foo)
    injector.register(NeedsPrimitive)
    instance = injector.resolve(NeedsPrimitive)
    assert isinstance(instance.foo, Foo)
    assert instance.count == 3


def test_injector_post_init_and_shutdown_errors():
    injector = Injector()
    injector.register(BadPostInit, BadPostInit)
    with pytest.raises(ContractError):
        injector.resolve(BadPostInit)

    injector.register(BadPreDestroy, BadPreDestroy, override=True)
    injector.resolve(BadPreDestroy)
    with pytest.raises(ContractError):
        injector.shutdown()


def test_injector_resolve_dependency_invalid_type():
    injector = Injector()
    with pytest.raises(TypeError):
        injector._resolver.resolve_dependency(object())


def test_injector_current_scope_name():
    assert current_scope_name() == 'global'
    with ScopeManager.enter_scope():
        assert current_scope_name() == 'request'
    with ScopeManager.enter_session():
        assert current_scope_name() == 'session'


def test_injector_is_cached_for_scopes():
    scope = ScopeManager(0)
    key = TypeKey(Foo)
    reg_singleton = Registration(factory=Foo, scope=Scope.SINGLETON, version=0)
    reg_request = Registration(factory=Foo, scope=Scope.REQUEST, version=0)
    reg_session = Registration(factory=Foo, scope=Scope.SESSION, version=0)

    assert _is_cached(scope, key, None) is False

    scope.get_instance(key, reg_singleton, Foo)
    assert _is_cached(scope, key, reg_singleton)

    with ScopeManager.enter_scope():
        ScopeManager.set_request_instance(key, Foo())
        assert _is_cached(scope, key, reg_request)
    with ScopeManager.enter_scope():
        ScopeManager.set_request_instance(key, None)
        assert _is_cached(scope, key, reg_request)

    with ScopeManager.enter_session():
        ScopeManager.set_session_instance(key, Foo())
        assert _is_cached(scope, key, reg_session)
    with ScopeManager.enter_session():
        ScopeManager.set_session_instance(key, None)
        assert _is_cached(scope, key, reg_session)


def test_injector_is_cached_requires_active_scope():
    scope = ScopeManager(0)
    key = TypeKey(Foo)
    reg_request = Registration(factory=Foo, scope=Scope.REQUEST, version=0)
    reg_session = Registration(factory=Foo, scope=Scope.SESSION, version=0)

    assert _is_cached(scope, key, reg_request) is False
    assert _is_cached(scope, key, reg_session) is False


def test_injector_register_decorator_with_parentheses():
    injector = Injector()

    @injector.register()
    class Baz:
        pass

    assert isinstance(injector.resolve(Baz), Baz)


def test_injector_register_missing_registration_raises(monkeypatch):
    injector = Injector()

    def noop_register(*_args, **_kwargs):
        return None

    def none_get(*_args, **_kwargs):
        return None

    monkeypatch.setattr(injector._registry, 'register', noop_register)
    monkeypatch.setattr(injector._registry, 'get', none_get)

    with pytest.raises(DependencyNotFoundError):
        injector.register(TypeKey(Foo), Foo)


def test_injector_resolve_dependency_with_name_key():
    injector = Injector()
    injector.register(NameKey('service.foo'), lambda: 'ok')
    assert injector._resolver.resolve_dependency(NameKey('service.foo')) == 'ok'


def test_injector_build_ctor_factory_skips_unannotated():
    injector = Injector()

    class NeedsHintless:
        def __init__(self, foo: Inject[Foo], bar):
            self.foo = foo
            self.bar = bar

    _, dep = injector._registry_ops.build_ctor_factory(NeedsHintless)
    assert 'foo' in dep
    assert 'bar' not in dep


def test_injector_build_ctor_factory_skips_inject_without_target():
    injector = Injector()

    class NeedsUnknown:
        def __init__(self, foo: Inject):  # type: ignore[valid-type]
            self.foo = foo

    _, dep = injector._registry_ops.build_ctor_factory(NeedsUnknown)
    assert dep == {}


def test_injector_lazy_target_variants():
    class EmptyLazy:
        __origin__ = Lazy
        __args__ = ()

    assert lazy_target(Lazy) is None
    assert lazy_target(EmptyLazy) is None


def test_injector_resolve_lazy_detects_cycle():
    injector = Injector()
    target_key = TypeKey(Foo)
    stack_token = _resolution_stack.set((target_key,))
    set_token = _resolution_set.set(frozenset({target_key}))
    try:
        with pytest.raises(DependencyCycleError):
            _resolve_lazy(injector, target_key)
    finally:
        _resolution_set.reset(set_token)
        _resolution_stack.reset(stack_token)


def test_injector_shutdown_no_singletons():
    injector = Injector()
    injector.shutdown()


def test_injector_shutdown_skips_missing_pre_destroy():
    class Plain:
        pass

    injector = Injector()
    injector.register(Plain, Plain)
    injector.resolve(Plain)
    injector.shutdown()


def test_injector_is_cached_transient_scope():
    scope = ScopeManager(0)
    key = TypeKey(Foo)
    reg_transient = Registration(factory=Foo, scope=Scope.TRANSIENT, version=0)
    assert _is_cached(scope, key, reg_transient) is False


def test_typing_get_type_hints_import_error(monkeypatch):
    import typing

    monkeypatch.delattr(typing, 'get_type_hints', raising=False)
    assert typing_get_type_hints(lambda: None) == {}
