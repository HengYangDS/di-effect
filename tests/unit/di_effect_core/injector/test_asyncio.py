"""Tests for AsyncInjector."""

# ============================================================================
# Imports
# ============================================================================

import asyncio
from typing import NoReturn

import pytest

import di_effect_core.injector.services.asyncio.resolver as async_resolver
from di_effect_core.computation.core import Computation
from di_effect_core.effect.core import Effect
from di_effect_core.exceptions.configuration.violation import ContractError
from di_effect_core.exceptions.resolution.cycle import DependencyCycleError
from di_effect_core.exceptions.resolution.missing import DependencyNotFoundError
from di_effect_core.exceptions.runtime.depth import ResolutionDepthExceededError
from di_effect_core.hooks.core import HookManager
from di_effect_core.hooks.core import hookimpl
from di_effect_core.injector.config import DIConfig
from di_effect_core.injector.config import ResourceLimits
from di_effect_core.injector.global_cache import clear_global_cache
from di_effect_core.injector.variants.asyncio import AsyncInjector
from di_effect_core.injector.variants.core import Injector
from di_effect_core.keys.core import NameKey
from di_effect_core.keys.core import TypeKey
from di_effect_core.markers.injection import Inject
from di_effect_core.registry.scope import Scope
from di_effect_core.result.base import Result
from di_effect_core.runtime.lazy import Lazy
from di_effect_core.scope.manager import ScopeManager

# ============================================================================
# Private Helpers
# ============================================================================


class Foo:
    pass


class Bar:
    def __init__(self, foo: Inject[Foo]) -> None:
        self.foo = foo


class PostInit:
    def __init__(self) -> None:
        self.ready = False

    def __post_init__(self) -> None:
        self.ready = True


class BadPostInit:
    def __post_init__(self) -> None:
        raise RuntimeError("boom")


# ============================================================================
# Tests
# ============================================================================


@pytest.mark.asyncio
async def test_async_injector_resolve_and_run() -> None:
    injector = AsyncInjector()
    injector.register(Foo, factory=Foo)

    async def make_bar() -> object:
        await asyncio.sleep(0)
        return Bar(foo=Foo())

    injector.register(Bar, factory=make_bar)
    assert isinstance(await injector.resolve(Foo), Foo)
    assert isinstance(await injector.resolve(Bar), Bar)

    async def compute(foo: Inject[Foo]) -> Result[Exception, Foo]:
        return Result.success(foo)

    result = await injector.run(Computation.from_function(compute))
    assert result.is_success()


@pytest.mark.asyncio
async def test_async_injector_lazy_resolution_and_cycle_guard() -> None:
    injector = AsyncInjector()
    injector.register(Foo, factory=Foo)

    lazy = await injector._resolve_dependency(Lazy[Foo])
    assert isinstance(lazy, Lazy)
    assert isinstance(await lazy, Foo)

    target = TypeKey(Foo)
    token = async_resolver._async_resolution_stack.set((target,))
    set_token = async_resolver._async_resolution_set.set(frozenset({target}))
    try:
        with pytest.raises(DependencyCycleError):
            await async_resolver._resolve_lazy_async(injector, target)
    finally:
        async_resolver._async_resolution_stack.reset(token)
        async_resolver._async_resolution_set.reset(set_token)


@pytest.mark.asyncio
async def test_async_injector_register_allows_class_registration() -> None:
    injector = AsyncInjector()
    injector.register(Foo)
    assert isinstance(await injector.resolve(Foo), Foo)

    with pytest.raises(TypeError):
        injector.register(NameKey("service.foo"))


@pytest.mark.asyncio
async def test_async_injector_resolve_missing_dependency() -> None:
    injector = AsyncInjector()
    with pytest.raises(DependencyNotFoundError):
        await injector.resolve(TypeKey(Foo))


@pytest.mark.asyncio
async def test_async_injector_resolve_cycle_detection() -> None:
    injector = AsyncInjector()
    target = TypeKey(Foo)
    token = async_resolver._async_resolution_stack.set((target,))
    set_token = async_resolver._async_resolution_set.set(frozenset({target}))
    try:
        with pytest.raises(DependencyCycleError):
            await injector.resolve(target)
    finally:
        async_resolver._async_resolution_stack.reset(token)
        async_resolver._async_resolution_set.reset(set_token)


@pytest.mark.asyncio
async def test_async_injector_resolve_depth_limit() -> None:
    injector = AsyncInjector(config=DIConfig(limits=ResourceLimits(max_resolution_depth=1)))
    injector.register(Foo, factory=Foo)
    injector.register(Bar, factory=Bar)

    stack_key = TypeKey(Foo)
    target = TypeKey(Bar)
    token = async_resolver._async_resolution_stack.set((stack_key,))
    set_token = async_resolver._async_resolution_set.set(frozenset({stack_key}))
    try:
        with pytest.raises(ResolutionDepthExceededError) as exc_info:
            await injector.resolve(target)
    finally:
        async_resolver._async_resolution_stack.reset(token)
        async_resolver._async_resolution_set.reset(set_token)

    assert exc_info.value.depth == 2
    assert exc_info.value.limit == 1


@pytest.mark.asyncio
async def test_async_injector_factory_error_path() -> None:
    injector = AsyncInjector()

    async def boom() -> NoReturn:
        raise RuntimeError("boom")

    injector.register(Foo, factory=boom)
    with pytest.raises(RuntimeError):
        await injector.resolve(Foo)


@pytest.mark.asyncio
async def test_async_injector_calls_post_init() -> None:
    injector = AsyncInjector()

    async def factory() -> object:
        return PostInit()

    injector.register(PostInit, factory=factory)
    instance = await injector.resolve(PostInit)
    assert instance.ready is True


@pytest.mark.asyncio
async def test_async_injector_post_init_error() -> None:
    injector = AsyncInjector()

    async def factory() -> object:
        return BadPostInit()

    injector.register(BadPostInit, factory=factory)
    with pytest.raises(ContractError):
        await injector.resolve(BadPostInit)


@pytest.mark.asyncio
async def test_async_injector_run_sync_computation() -> None:
    injector = AsyncInjector()
    injector.register(Foo, factory=Foo)

    def compute(foo: Inject[Foo]) -> Result[Exception, int]:
        return Result.success(1 if isinstance(foo, Foo) else 0)

    result = await injector.run(Computation.from_function(compute))
    assert result.unwrap() == 1


@pytest.mark.asyncio
async def test_async_injector_scope_context() -> None:
    injector = AsyncInjector()
    injector.register(Foo, factory=Foo)

    async with injector.scope():
        resolved = await injector.resolve(Foo)
        assert isinstance(resolved, Foo)


@pytest.mark.asyncio
async def test_async_injector_session_scope_context() -> None:
    injector = AsyncInjector()
    injector.register(Foo, factory=Foo)

    async with injector.session_scope():
        resolved = await injector.resolve(Foo)
        assert isinstance(resolved, Foo)


@pytest.mark.asyncio
async def test_async_injector_sync_factory_receives_request_scope() -> None:
    injector = AsyncInjector()

    class RequestValue:
        pass

    def factory() -> object:
        current = ScopeManager.current()
        if current is None:
            return None
        return current.get(NameKey("request_id"))

    injector.register(RequestValue, factory=factory, scope=Scope.REQUEST)

    async with injector.scope(request_id="req-1"):
        resolved = await injector.resolve(RequestValue)
        assert resolved == "req-1"


@pytest.mark.asyncio
async def test_async_injector_sync_factory_receives_session_scope() -> None:
    injector = AsyncInjector()

    class SessionValue:
        pass

    def factory() -> object:
        current = ScopeManager.current_session()
        if current is None:
            return None
        return current.get(NameKey("tenant"))

    injector.register(SessionValue, factory=factory, scope=Scope.SESSION)

    async with injector.session_scope(tenant="acme"):
        resolved = await injector.resolve(SessionValue)
        assert resolved == "acme"


@pytest.mark.asyncio
async def test_async_injector_resolve_dependency_variants() -> None:
    injector = AsyncInjector()
    injector.register(NameKey("service.foo"), factory=lambda: "ok")

    assert await injector._resolve_dependency(NameKey("service.foo")) == "ok"
    with pytest.raises(TypeError):
        await injector._resolve_dependency(object())


@pytest.mark.asyncio
async def test_async_injector_resolve_emits_hook_events() -> None:
    events = []

    class Plugin:
        @hookimpl
        def on_event(self, event: object) -> None:
            events.append(event.name)

    hooks = HookManager()
    hooks.register(Plugin())
    injector = AsyncInjector(hooks=hooks)
    injector.register(Foo, factory=Foo)
    await injector.resolve(Foo)
    assert "di.resolve.start" in events
    assert "di.resolve.end" in events


@pytest.mark.asyncio
async def test_async_injector_resolve_error_emits_hook_event() -> None:
    events = []

    class Plugin:
        @hookimpl
        def on_event(self, event: object) -> None:
            events.append(event.name)

    hooks = HookManager()
    hooks.register(Plugin())
    injector = AsyncInjector(hooks=hooks)

    async def boom() -> NoReturn:
        raise RuntimeError("boom")

    injector.register(Foo, factory=boom)
    with pytest.raises(RuntimeError):
        await injector.resolve(Foo)
    assert "di.resolve.error" in events


@pytest.mark.asyncio
async def test_async_injector_run_emits_computation_events() -> None:
    events = []

    class Plugin:
        @hookimpl
        def on_event(self, event: object) -> None:
            events.append(event.name)

    hooks = HookManager()
    hooks.register(Plugin())
    injector = AsyncInjector(hooks=hooks)
    injector.register(Foo, factory=Foo)

    def compute(foo: Inject[Foo]) -> Result[Exception, Foo]:
        return Result.success(foo)

    result = await injector.run(Computation.from_function(compute))
    assert result.is_success()
    assert "di.computation.start" in events
    assert "di.computation.end" in events


@pytest.mark.asyncio
async def test_async_injector_run_async_callable_requires_result() -> None:
    injector = AsyncInjector()

    async def compute() -> int:
        return 1

    with pytest.raises(ContractError):
        await injector.run(compute)


@pytest.mark.asyncio
async def test_async_injector_run_sync_effect_requires_result() -> None:
    injector = AsyncInjector()
    bad_effect = Effect(lambda _ctx: 1)
    comp = Computation(fn=lambda: Result.success(1), effect=bad_effect)
    with pytest.raises(ContractError):
        await injector.run(comp)


@pytest.mark.asyncio
async def test_async_injector_helpers_and_properties() -> None:
    clear_global_cache()
    injector = AsyncInjector(config=DIConfig(use_global_cache=True))
    assert injector.registry is injector._registry
    assert injector.dependency_graph is injector._graph

    injector.add_dependency(TypeKey(Foo), TypeKey(Bar))
    injector.register(NameKey("cache"), factory=lambda: "ok")
    injector.alias(NameKey("alias"), NameKey("cache"))
    injector.register_cached(NameKey("cached"), lambda: "cached")

    resolved = await injector.resolve_all({"value": NameKey("alias"), "cached": NameKey("cached")})
    assert resolved["value"] == "ok"
    assert resolved["cached"] == "cached"

    snapshot = injector.plan_cache_snapshot()
    assert snapshot["policy"] in ("valid", "compatible")

    pruned = injector.plan_cache_prune()
    assert "remaining" in pruned

    diagnostics = injector.diagnostics()
    assert "registered" in diagnostics

    injector.clear_session()
    injector.shutdown()


def test_async_injector_emits_to_the_hook_manager_it_is_given() -> None:
    events = []

    class Plugin:
        @hookimpl
        def on_event(self, event: object) -> None:
            events.append(event.name)

    hooks = HookManager()
    hooks.register(Plugin())
    injector = AsyncInjector(hooks=hooks)
    injector.register(Foo, factory=Foo)

    asyncio.run(injector.resolve(Foo))

    assert injector.hooks is hooks
    assert Injector(hooks=hooks).hooks is hooks
    assert events[:1] == ["di.resolve.start"]
    with pytest.raises(AttributeError):
        injector.hooks = HookManager()
    with pytest.raises(AttributeError):
        Injector().hooks = HookManager()
