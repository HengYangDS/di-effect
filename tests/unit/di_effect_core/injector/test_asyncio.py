"""Tests for AsyncInjector."""

# ============================================================================
# Imports
# ============================================================================

import asyncio

import pytest

from di_effect_core.computation.core import Computation
from di_effect_core.exceptions.contract import ContractError
from di_effect_core.exceptions.cycle import DependencyCycleError
from di_effect_core.exceptions.missing import DependencyNotFoundError
from di_effect_core.exceptions.resource import ResolutionDepthExceededError
from di_effect_core.hooks.core import HookManager
from di_effect_core.hooks.core import hookimpl
from di_effect_core.injector.asyncio import AsyncInjector
from di_effect_core.injector.asyncio import _async_resolution_set
from di_effect_core.injector.asyncio import _async_resolution_stack
from di_effect_core.injector.asyncio import _resolve_lazy_async
from di_effect_core.injector.config import DIConfig
from di_effect_core.injector.config import ResourceLimits
from di_effect_core.injector.global_cache import clear_global_cache
from di_effect_core.keys.core import NameKey
from di_effect_core.keys.core import TypeKey
from di_effect_core.markers.injection import Inject
from di_effect_core.registry.scope import Scope
from di_effect_core.result.base import Result
from di_effect_core.runtime.effect import Effect
from di_effect_core.runtime.lazy import Lazy
from di_effect_core.scope.manager import ScopeManager

# ============================================================================
# Helpers
# ============================================================================


class Foo:
    pass


class Bar:
    def __init__(self, foo: Inject[Foo]):
        self.foo = foo


class PostInit:
    def __init__(self):
        self.ready = False

    def __post_init__(self):
        self.ready = True


class BadPostInit:
    def __post_init__(self):
        raise RuntimeError('boom')


# ============================================================================
# Tests
# ============================================================================


@pytest.mark.asyncio
async def test_async_injector_resolve_and_run():
    injector = AsyncInjector()
    injector.register(Foo, factory=Foo)

    async def make_bar():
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
async def test_async_injector_lazy_resolution_and_cycle_guard():
    injector = AsyncInjector()
    injector.register(Foo, factory=Foo)

    lazy = await injector._resolve_dependency(Lazy[Foo])
    assert isinstance(lazy, Lazy)
    assert isinstance(await lazy, Foo)

    target = TypeKey(Foo)
    token = _async_resolution_stack.set((target,))
    set_token = _async_resolution_set.set(frozenset({target}))
    try:
        with pytest.raises(DependencyCycleError):
            await _resolve_lazy_async(injector, target)
    finally:
        _async_resolution_stack.reset(token)
        _async_resolution_set.reset(set_token)


@pytest.mark.asyncio
async def test_async_injector_register_allows_class_registration():
    injector = AsyncInjector()
    injector.register(Foo)
    assert isinstance(await injector.resolve(Foo), Foo)

    with pytest.raises(TypeError):
        injector.register(NameKey('service.foo'))


@pytest.mark.asyncio
async def test_async_injector_resolve_missing_dependency():
    injector = AsyncInjector()
    with pytest.raises(DependencyNotFoundError):
        await injector.resolve(TypeKey(Foo))


@pytest.mark.asyncio
async def test_async_injector_resolve_cycle_detection():
    injector = AsyncInjector()
    target = TypeKey(Foo)
    token = _async_resolution_stack.set((target,))
    set_token = _async_resolution_set.set(frozenset({target}))
    try:
        with pytest.raises(DependencyCycleError):
            await injector.resolve(target)
    finally:
        _async_resolution_stack.reset(token)
        _async_resolution_set.reset(set_token)


@pytest.mark.asyncio
async def test_async_injector_resolve_depth_limit():
    injector = AsyncInjector(config=DIConfig(limits=ResourceLimits(max_resolution_depth=1)))
    injector.register(Foo, factory=Foo)
    injector.register(Bar, factory=Bar)

    stack_key = TypeKey(Foo)
    target = TypeKey(Bar)
    token = _async_resolution_stack.set((stack_key,))
    set_token = _async_resolution_set.set(frozenset({stack_key}))
    try:
        with pytest.raises(ResolutionDepthExceededError) as exc_info:
            await injector.resolve(target)
    finally:
        _async_resolution_stack.reset(token)
        _async_resolution_set.reset(set_token)

    assert exc_info.value.depth == 2
    assert exc_info.value.limit == 1


@pytest.mark.asyncio
async def test_async_injector_factory_error_path():
    injector = AsyncInjector()

    async def boom():
        raise RuntimeError('boom')

    injector.register(Foo, factory=boom)
    with pytest.raises(RuntimeError):
        await injector.resolve(Foo)


@pytest.mark.asyncio
async def test_async_injector_calls_post_init():
    injector = AsyncInjector()

    async def factory():
        return PostInit()

    injector.register(PostInit, factory=factory)
    instance = await injector.resolve(PostInit)
    assert instance.ready is True


@pytest.mark.asyncio
async def test_async_injector_post_init_error():
    injector = AsyncInjector()

    async def factory():
        return BadPostInit()

    injector.register(BadPostInit, factory=factory)
    with pytest.raises(ContractError):
        await injector.resolve(BadPostInit)


@pytest.mark.asyncio
async def test_async_injector_run_sync_computation():
    injector = AsyncInjector()
    injector.register(Foo, factory=Foo)

    def compute(foo: Inject[Foo]) -> Result[Exception, int]:
        return Result.success(1 if isinstance(foo, Foo) else 0)

    result = await injector.run(Computation.from_function(compute))
    assert result.unwrap() == 1


@pytest.mark.asyncio
async def test_async_injector_scope_context():
    injector = AsyncInjector()
    injector.register(Foo, factory=Foo)

    async with injector.scope():
        resolved = await injector.resolve(Foo)
        assert isinstance(resolved, Foo)


@pytest.mark.asyncio
async def test_async_injector_session_scope_context():
    injector = AsyncInjector()
    injector.register(Foo, factory=Foo)

    async with injector.session_scope():
        resolved = await injector.resolve(Foo)
        assert isinstance(resolved, Foo)

    async with injector.tenant_scope():
        resolved = await injector.resolve(Foo)
        assert isinstance(resolved, Foo)


@pytest.mark.asyncio
async def test_async_injector_sync_factory_receives_request_scope():
    injector = AsyncInjector()

    class RequestValue:
        pass

    def factory():
        current = ScopeManager.current()
        if current is None:
            return None
        return current.get(NameKey('request_id'))

    injector.register(RequestValue, factory=factory, scope=Scope.REQUEST)

    async with injector.scope(request_id='req-1'):
        resolved = await injector.resolve(RequestValue)
        assert resolved == 'req-1'


@pytest.mark.asyncio
async def test_async_injector_sync_factory_receives_session_scope():
    injector = AsyncInjector()

    class SessionValue:
        pass

    def factory():
        current = ScopeManager.current_session()
        if current is None:
            return None
        return current.get(NameKey('tenant'))

    injector.register(SessionValue, factory=factory, scope=Scope.SESSION)

    async with injector.session_scope(tenant='acme'):
        resolved = await injector.resolve(SessionValue)
        assert resolved == 'acme'


@pytest.mark.asyncio
async def test_async_injector_resolve_dependency_variants():
    injector = AsyncInjector()
    injector.register(NameKey('service.foo'), factory=lambda: 'ok')

    assert await injector._resolve_dependency(NameKey('service.foo')) == 'ok'
    with pytest.raises(TypeError):
        await injector._resolve_dependency(object())


@pytest.mark.asyncio
async def test_async_injector_resolve_emits_hook_events():
    events = []

    class Plugin:
        @hookimpl
        def on_event(self, event):
            events.append(event.name)

    hooks = HookManager()
    hooks.register(Plugin())
    injector = AsyncInjector()
    injector._hooks = hooks
    injector.register(Foo, factory=Foo)
    await injector.resolve(Foo)
    assert 'di.resolve.start' in events
    assert 'di.resolve.end' in events


@pytest.mark.asyncio
async def test_async_injector_resolve_error_emits_hook_event():
    events = []

    class Plugin:
        @hookimpl
        def on_event(self, event):
            events.append(event.name)

    hooks = HookManager()
    hooks.register(Plugin())
    injector = AsyncInjector()
    injector._hooks = hooks

    async def boom():
        raise RuntimeError('boom')

    injector.register(Foo, factory=boom)
    with pytest.raises(RuntimeError):
        await injector.resolve(Foo)
    assert 'di.resolve.error' in events


@pytest.mark.asyncio
async def test_async_injector_run_emits_computation_events():
    events = []

    class Plugin:
        @hookimpl
        def on_event(self, event):
            events.append(event.name)

    hooks = HookManager()
    hooks.register(Plugin())
    injector = AsyncInjector()
    injector._hooks = hooks
    injector.register(Foo, factory=Foo)

    def compute(foo: Inject[Foo]) -> Result[Exception, Foo]:
        return Result.success(foo)

    result = await injector.run(Computation.from_function(compute))
    assert result.is_success()
    assert 'di.computation.start' in events
    assert 'di.computation.end' in events


@pytest.mark.asyncio
async def test_async_injector_run_async_callable_requires_result():
    injector = AsyncInjector()

    async def compute() -> int:
        return 1

    with pytest.raises(ContractError):
        await injector.run(compute)


@pytest.mark.asyncio
async def test_async_injector_run_sync_effect_requires_result():
    injector = AsyncInjector()
    bad_effect = Effect(lambda _ctx: 1)
    comp = Computation(fn=lambda: Result.success(1), effect=bad_effect)
    with pytest.raises(ContractError):
        await injector.run(comp)


@pytest.mark.asyncio
async def test_async_injector_helpers_and_properties():
    clear_global_cache()
    injector = AsyncInjector(config=DIConfig(use_global_cache=True))
    assert injector.registry is injector._registry
    assert injector.dependency_graph is injector._graph

    injector.add_dependency(TypeKey(Foo), TypeKey(Bar))
    injector.register(NameKey('cache'), factory=lambda: 'ok')
    injector.alias(NameKey('alias'), NameKey('cache'))
    injector.register_cached(NameKey('cached'), lambda: 'cached')

    resolved = await injector.resolve_all({'value': NameKey('alias'), 'cached': NameKey('cached')})
    assert resolved['value'] == 'ok'
    assert resolved['cached'] == 'cached'

    snapshot = injector.plan_cache_snapshot()
    assert snapshot['policy'] in ('valid', 'compatible')

    pruned = injector.plan_cache_prune()
    assert 'remaining' in pruned

    diagnostics = injector.diagnostics()
    assert 'registered' in diagnostics

    injector.clear_session()
    injector.shutdown()
