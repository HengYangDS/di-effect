"""Tests for injector wrapper helpers."""

# ============================================================================
# Imports
# ============================================================================

import warnings

from di_effect_core.computation.core import Computation
from di_effect_core.hooks.core import HookManager
from di_effect_core.hooks.core import hookimpl
from di_effect_core.injector.config import DIConfig
from di_effect_core.injector.core import Injector
from di_effect_core.keys.core import TypeKey
from di_effect_core.markers.injection import Inject
from di_effect_core.result.base import Result

# ============================================================================
# Helpers
# ============================================================================


class Foo:
    pass


# ============================================================================
# Tests
# ============================================================================


def test_injector_wrappers_plan_cache_entries_and_diagnostics():
    config = DIConfig(auto_compile=True, compile_threshold=1, diagnostics_level='debug')
    injector = Injector(config=config)
    injector.register(Foo, lambda: Foo())

    def compute(foo: Inject[Foo]) -> Result[Exception, int]:
        return Result.success(1)

    comp = Computation.from_function(compute)
    injector.run(comp)
    injector.run(comp)

    entries = injector.plan_cache_entries()
    assert entries

    diagnostics = injector.diagnostics()
    assert 'plan_cache_entries' in diagnostics


def test_injector_diagnostics_without_debug_excludes_entries():
    injector = Injector()
    diagnostics = injector.diagnostics()
    assert 'plan_cache_entries' not in diagnostics


def test_injector_wrapper_internal_helpers():
    injector = Injector()
    injector.register(Foo, lambda: Foo())

    key = TypeKey(Foo)
    reg = injector.registry.get(key, resolve_alias=False)

    instance = injector._create_instance(key, reg)
    assert isinstance(instance, Foo)
    assert isinstance(injector._resolve_precompiled(key, reg), Foo)
    assert isinstance(injector._resolve_registered(key, reg, stack=()), Foo)

    def compute(foo: Inject[Foo]) -> Result[Exception, int]:
        return Result.success(1)

    comp = Computation.from_function(compute)
    result = injector._interpret(comp)
    assert result.unwrap() == 1

    plan, compile_ms = injector._compile_plan(comp)
    assert compile_ms >= 0.0
    result = injector._execute_plan(plan, {})
    assert result.unwrap() == 1

    comp_key = injector._comp_cache_key(comp)
    injector._call_counts[comp_key] = 0
    result, compilation_time = injector._run_computation(comp, {}, comp_key=comp_key)
    assert result.unwrap() == 1
    assert compilation_time >= 0.0

    assert injector._run_with_hooks(comp, lambda: Result.success(2)).unwrap() == 2

    payload = injector._plan_cache_prune(strict=False, reason='manual')
    assert 'removed' in payload


def test_injector_require_markers_modes():
    def compute(value: int) -> Result[Exception, int]:
        return Result.success(value)

    comp = Computation.from_function(compute, strict=False)

    injector = Injector(config=DIConfig(strict_markers='off'))
    injector._require_markers(comp)

    injector_warn = Injector(config=DIConfig(strict_markers='warn', diagnostics_level='debug'))
    with warnings.catch_warnings(record=True) as records:
        injector_warn._require_markers(comp)
    assert records


def test_injector_emit_plan_events_with_hooks():
    events = []

    class Plugin:
        @hookimpl
        def on_event(self, event):
            events.append(event.name)

    hooks = HookManager()
    hooks.register(Plugin())
    injector = Injector(hooks=hooks, config=DIConfig(auto_compile=True, compile_threshold=1))
    injector.register(Foo, lambda: Foo())

    def compute(foo: Inject[Foo]) -> Result[Exception, int]:
        return Result.success(1)

    comp = Computation.from_function(compute)
    plan, _compile_ms = injector._compile_plan(comp)
    injector._emit_plan_event('di.plan.run', plan, duration_ms=0.1)
    injector._emit_plan_cache_event(
        'di.plan.prune',
        removed=1,
        remaining=0,
        mode='valid',
        plan_ids=[plan.plan_id],
        reason='manual',
    )

    assert 'di.plan.run' in events
    assert 'di.plan.prune' in events
