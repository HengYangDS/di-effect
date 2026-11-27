"""Tests for injector wrapper helpers."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_core.computation.core import Computation
from di_effect_core.events.envelope import EventEnvelope
from di_effect_core.hooks.core import HookManager
from di_effect_core.hooks.core import hookimpl
from di_effect_core.injector.config import DIConfig
from di_effect_core.injector.plan_cache.ops import plan_cache_prune_with_reason
from di_effect_core.injector.variants.core import Injector
from di_effect_core.keys.core import TypeKey
from di_effect_core.markers.injection import Inject
from di_effect_core.result.base import Result

# ============================================================================
# Private Helpers
# ============================================================================


class Foo:
    pass


# ============================================================================
# Tests
# ============================================================================


def test_injector_wrappers_plan_cache_entries_and_diagnostics() -> None:
    config = DIConfig(auto_compile=True, compile_threshold=1, diagnostics_level="debug")
    injector = Injector(config=config)
    injector.register(Foo, Foo)

    def compute(foo: Inject[Foo]) -> Result[Exception, int]:
        return Result.success(1)

    comp = Computation.from_function(compute)
    injector.run(comp)
    injector.run(comp)

    entries = injector.plan_cache_entries()
    assert entries

    diagnostics = injector.diagnostics()
    assert "plan_cache_entries" in diagnostics


def test_injector_diagnostics_without_debug_excludes_entries() -> None:
    injector = Injector()
    diagnostics = injector.diagnostics()
    assert "plan_cache_entries" not in diagnostics


def test_injector_wrapper_internal_helpers() -> None:
    injector = Injector()
    injector.register(Foo, Foo)

    key = TypeKey(Foo)
    reg = injector.registry.get(key, resolve_alias=False)
    assert reg is not None

    instance = injector._resolver.create_instance(key, reg)
    assert isinstance(instance, Foo)
    assert isinstance(injector._resolver.resolve_precompiled(key, reg), Foo)
    assert isinstance(injector._resolver.resolve_registered(key, reg, stack=()), Foo)

    def compute(foo: Inject[Foo]) -> Result[Exception, int]:
        return Result.success(1)

    comp = Computation.from_function(compute)
    result = injector._executor.interpret(comp, {})
    assert result.unwrap() == 1

    plan, compile_ms = injector._executor.compile_plan(comp)
    assert compile_ms >= 0.0
    result = injector._executor.execute_plan(plan, {})
    assert result.unwrap() == 1

    comp_key = injector._executor.comp_cache_key(comp)
    injector._call_counts[comp_key] = 0
    result, compilation_time = injector._executor.run_computation(comp, {}, comp_key=comp_key)
    assert result.unwrap() == 1
    assert compilation_time >= 0.0

    assert injector._executor.run_with_hooks(comp, lambda: Result.success(2)).unwrap() == 2

    payload = plan_cache_prune_with_reason(injector, strict=False, reason="manual")
    assert "removed" in payload


def test_injector_require_markers_modes() -> None:
    def compute(value: int) -> Result[Exception, int]:
        return Result.success(value)

    comp = Computation.from_function(compute, strict=False)

    injector = Injector(config=DIConfig(strict_markers="off"))
    injector._executor.require_markers(comp)

    injector_warn = Injector(config=DIConfig(strict_markers="warn", diagnostics_level="debug"))
    with pytest.warns(RuntimeWarning, match="Dependency annotation contract violation"):
        injector_warn._executor.require_markers(comp)


def test_injector_emit_plan_events_with_hooks() -> None:
    events = []

    class Plugin:
        @hookimpl
        def on_event(self, event: EventEnvelope) -> None:
            events.append(event.name)

    hooks = HookManager()
    hooks.register(Plugin())
    injector = Injector(hooks=hooks, config=DIConfig(auto_compile=True, compile_threshold=1))
    injector.register(Foo, Foo)

    def compute(foo: Inject[Foo]) -> Result[Exception, int]:
        return Result.success(1)

    comp = Computation.from_function(compute)
    plan, _compile_ms = injector._executor.compile_plan(comp)
    injector._executor.emit_plan_event("di.plan.run", plan, duration_ms=0.1)
    injector._executor.emit_plan_cache_event(
        "di.plan.prune",
        removed=1,
        remaining=0,
        mode="valid",
        plan_ids=[plan.plan_id],
        reason="manual",
    )

    assert "di.plan.run" in events
    assert "di.plan.prune" in events
