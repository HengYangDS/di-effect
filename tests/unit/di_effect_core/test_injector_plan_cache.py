"""Plan-cache and precompiled resolution tests for Injector."""

# ============================================================================
# Imports
# ============================================================================

from typing import NoReturn

import pytest

from di_effect_core.computation.core import Computation
from di_effect_core.events.envelope import EventEnvelope
from di_effect_core.exceptions.configuration.violation import ContractError
from di_effect_core.exceptions.resolution.cycle import DependencyCycleError
from di_effect_core.hooks.core import HookManager
from di_effect_core.hooks.core import hookimpl
from di_effect_core.injector.config import DIConfig
from di_effect_core.injector.config import ResourceLimits
from di_effect_core.injector.resolution import RESOLUTION_STACK_VAR
from di_effect_core.injector.variants.core import Injector
from di_effect_core.keys.core import TypeKey
from di_effect_core.markers.injection import Inject
from di_effect_core.registry.scope import Scope
from di_effect_core.result.base import Result
from di_effect_core.runtime.lazy import Lazy

# ============================================================================
# Private Helpers
# ============================================================================


class Foo:
    pass


class Bar:
    def __init__(self, foo: Inject[Foo]) -> None:
        self.foo = foo


# ============================================================================
# Tests
# ============================================================================


def test_injector_compile_cache_size_requires_positive() -> None:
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
def test_injector_limits_require_positive(limits: object, message: object) -> None:
    with pytest.raises(ValueError, match=message):
        Injector(config=DIConfig(limits=limits))


def test_injector_plan_cache_eviction_lru() -> None:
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


def test_injector_plan_cache_shared_across_instances() -> None:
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


def test_injector_plan_cache_clear_resets_stats() -> None:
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


def test_injector_plan_cache_snapshot_includes_plan_id() -> None:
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


def test_injector_plan_cache_prune_invalid() -> None:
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


def test_injector_plan_cache_prune_strict_removes_version_mismatch() -> None:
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


def test_injector_plan_cache_prune_uses_policy() -> None:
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


def test_injector_plan_cache_auto_prune_snapshot() -> None:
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


def test_injector_compiled_plan_uses_precompiled_resolver(monkeypatch: pytest.MonkeyPatch) -> None:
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

    def _fail(*_args: object, **_kwargs: object) -> NoReturn:
        raise AssertionError('Expected precompiled resolver path')

    import di_effect_core.injector.plan_ops.execute as plan_execute

    monkeypatch.setattr(plan_execute, 'resolve_dependency', _fail)
    result = injector.run(comp)
    assert result.unwrap() == 1


def test_injector_compiled_plan_falls_back_for_lazy_dependency() -> None:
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


def test_injector_compile_marks_missing_registration() -> None:
    injector = Injector()

    def compute(foo: Inject[Foo]) -> Result[Exception, int]:
        return Result.success(1)

    comp = Computation.from_function(compute)
    plan = injector.compile_spec(comp)
    dep = plan.dependencies[0]
    assert dep.dep_key is None
    assert dep.reg is None


def test_injector_compile_spec_accepts_callable_and_run_plan() -> None:
    injector = Injector()
    injector.register(Foo, Foo)

    def compute(foo: Inject[Foo]) -> Result[Exception, int]:
        return Result.success(7)

    plan = injector.compile_spec(compute)
    result = injector.run_plan(plan)
    assert result.unwrap() == 7


def test_injector_resolve_precompiled_detects_cycle() -> None:
    injector = Injector()
    injector.register(Foo, Foo)
    key = TypeKey(Foo)
    reg = injector.registry.get(key, resolve_alias=False)
    token = RESOLUTION_STACK_VAR.set((key,))
    try:
        with pytest.raises(DependencyCycleError):
            injector._resolver.resolve_precompiled(key, reg)
    finally:
        RESOLUTION_STACK_VAR.reset(token)


def test_injector_resolve_precompiled_calls_error_hook() -> None:
    injector = Injector()

    class Broken:
        pass

    def factory() -> NoReturn:
        raise RuntimeError('boom')

    injector.register(Broken, factory)
    key = TypeKey(Broken)
    reg = injector.registry.get(key, resolve_alias=False)

    with pytest.raises(RuntimeError):
        injector._resolver.resolve_precompiled(key, reg)


def test_injector_resolve_precompiled_calls_error_hook_with_listeners() -> None:
    calls = []

    class Plugin:
        @hookimpl
        def on_event(self, event: EventEnvelope) -> None:
            if event.name == 'di.resolve.error':
                calls.append(event.name)

    hooks = HookManager()
    hooks.register(Plugin())
    injector = Injector(hooks=hooks)

    class BrokenWithHooks:
        pass

    def factory() -> NoReturn:
        raise RuntimeError('boom')

    injector.register(BrokenWithHooks, factory)
    key = TypeKey(BrokenWithHooks)
    reg = injector.registry.get(key, resolve_alias=False)

    with pytest.raises(RuntimeError):
        injector._resolver.resolve_precompiled(key, reg)

    assert calls


def test_injector_plan_cache_shared_size_mismatch_raises(monkeypatch: pytest.MonkeyPatch) -> None:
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


def test_injector_plan_cache_stats_to_dict() -> None:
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
