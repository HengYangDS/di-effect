"""Regression tests for the 2026-12-30 repository audit findings in di-effect-core."""

# ============================================================================
# Imports
# ============================================================================

import asyncio

import pytest

from di_effect_core.computation.core import Computation
from di_effect_core.events.envelope import EventEnvelope
from di_effect_core.exceptions.resolution.missing import DependencyNotFoundError
from di_effect_core.exceptions.runtime.capacity import GraphSizeExceededError
from di_effect_core.hooks.core import HookManager
from di_effect_core.hooks.core import hookimpl
from di_effect_core.injector.config import DIConfig
from di_effect_core.injector.config import ResourceLimits
from di_effect_core.injector.global_cache import clear_global_cache
from di_effect_core.injector.plan_ops.compile import compile_plan
from di_effect_core.injector.plan_ops.execute import execute_plan
from di_effect_core.injector.variants.asyncio import AsyncInjector
from di_effect_core.injector.variants.core import Injector
from di_effect_core.keys.core import NameKey
from di_effect_core.markers.injection import Inject
from di_effect_core.registry.scope import Scope
from di_effect_core.result.base import Result
from di_effect_core.serde.core import safe_encode

# ============================================================================
# Tests
# ============================================================================


@pytest.mark.asyncio
async def test_request_scope_instance_is_shared_across_async_tasks() -> None:
    injector = AsyncInjector()
    calls = 0

    def make_x() -> object:
        nonlocal calls
        calls += 1
        return object()

    injector.register(NameKey("x"), make_x, scope=Scope.REQUEST)
    async with injector.scope():
        resolved = await injector.resolve_all({"a": NameKey("x"), "b": NameKey("x")})
        again = await injector.resolve(NameKey("x"))
        assert resolved["a"] is resolved["b"]
        assert again is resolved["a"]
        assert calls == 1


def test_plan_cache_key_includes_computation_effect() -> None:
    injector = Injector(config=DIConfig(auto_compile=True, compile_threshold=1))

    def compute() -> Result[Exception, int]:
        return Result.success(1)

    comp = Computation.from_function(compute)
    mapped = comp.map(lambda value: value * 10)
    assert injector.run(comp).unwrap() == 1
    assert injector.run(mapped).unwrap() == 10


def test_global_cache_serves_each_injector_its_own_instance() -> None:
    clear_global_cache()
    try:
        first, second = object(), object()
        injector_a = Injector(config=DIConfig(use_global_cache=True))
        injector_b = Injector(config=DIConfig(use_global_cache=True))
        injector_a.register_cached(NameKey("svc"), lambda: first, cache_key=lambda: "k")
        injector_b.register_cached(NameKey("svc"), lambda: second, cache_key=lambda: "k")
        assert injector_a.resolve(NameKey("svc")) is first
        assert injector_b.resolve(NameKey("svc")) is second
    finally:
        clear_global_cache()


def test_failed_registration_leaves_registry_unchanged() -> None:
    injector = Injector(config=DIConfig(limits=ResourceLimits(max_graph_size=1)))

    class Leaf:
        pass

    class Dependent:
        def __init__(self, leaf: Inject[Leaf]) -> None:
            self.leaf = leaf

    with pytest.raises(GraphSizeExceededError):
        injector.register(Dependent)
    with pytest.raises(GraphSizeExceededError):
        injector.register(Dependent)


def test_name_key_equality_ignores_display() -> None:
    injector = Injector()
    injector.register(NameKey("svc", display="Service"), lambda: "ok")
    assert injector.resolve(NameKey("svc")) == "ok"


def test_safe_encode_shared_reference_is_not_a_cycle() -> None:
    shared = [1, 2]
    assert safe_encode([shared, shared]) == [[1, 2], [1, 2]]


def test_plan_run_error_event_emitted_for_missing_dependency() -> None:
    events: list[EventEnvelope] = []

    class Plugin:
        @hookimpl
        def on_event(self, event: EventEnvelope) -> None:
            if event.name == "di.plan.run":
                events.append(event)

    hooks = HookManager()
    hooks.register(Plugin())
    injector = Injector(hooks=hooks)

    class Missing:
        pass

    def compute(missing: Inject[Missing]) -> Result[Exception, int]:
        return Result.success(1)

    plan, _ = compile_plan(injector, Computation.from_function(compute))
    with pytest.raises(DependencyNotFoundError):
        execute_plan(injector, plan, {})
    assert events
    assert events[0].payload.get("error") is not None


class _BaseFailure(BaseException):
    """A BaseException that is not cancellation."""


@pytest.mark.asyncio
async def test_async_singleton_waiter_released_on_base_exception() -> None:
    injector = AsyncInjector()
    started, gate = asyncio.Event(), asyncio.Event()

    async def factory() -> object:
        started.set()
        await gate.wait()
        raise _BaseFailure

    injector.register(NameKey("boom"), factory=factory, scope=Scope.SINGLETON)

    async def captured(task: asyncio.Task[object]) -> object:
        try:
            return await task
        except BaseException as exc:  # noqa: BLE001
            return exc

    first = asyncio.create_task(injector.resolve(NameKey("boom")))
    await asyncio.wait_for(started.wait(), 5)
    second = asyncio.create_task(injector.resolve(NameKey("boom")))
    await asyncio.sleep(0.01)
    gate.set()
    first_result = await asyncio.wait_for(captured(first), 5)
    second_result = await asyncio.wait_for(captured(second), 5)
    assert isinstance(first_result, _BaseFailure)
    assert isinstance(second_result, _BaseFailure)
