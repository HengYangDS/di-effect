"""Tests for AsyncInjector."""

# ============================================================================
# Imports
# ============================================================================

import asyncio

import pytest

from di_effect_core.async_injector import AsyncInjector
from di_effect_core.async_injector import _async_resolution_stack
from di_effect_core.async_injector import _resolve_lazy_async
from di_effect_core.computation import Computation
from di_effect_core.exceptions import DependencyCycleError
from di_effect_core.exceptions import DependencyNotFoundError
from di_effect_core.keys import NameKey
from di_effect_core.keys import TypeKey
from di_effect_core.lazy import Lazy
from di_effect_core.markers import Inject
from di_effect_core.result.core import Result

# ============================================================================
# Helpers
# ============================================================================


class Foo:
    pass


class Bar:
    def __init__(self, foo: Inject[Foo]):
        self.foo = foo


# ============================================================================
# Tests
# ============================================================================


@pytest.mark.asyncio
async def test_async_injector_resolve_and_run():
    injector = AsyncInjector()
    injector.register(Foo, factory=lambda: Foo())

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
    injector.register(Foo, factory=lambda: Foo())

    lazy = await injector._resolve_dependency(Lazy[Foo])
    assert isinstance(lazy, Lazy)
    assert isinstance(await lazy, Foo)

    target = TypeKey(Foo)
    token = _async_resolution_stack.set((target,))
    try:
        with pytest.raises(DependencyCycleError):
            await _resolve_lazy_async(injector, target)
    finally:
        _async_resolution_stack.reset(token)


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
    try:
        with pytest.raises(DependencyCycleError):
            await injector.resolve(target)
    finally:
        _async_resolution_stack.reset(token)


@pytest.mark.asyncio
async def test_async_injector_factory_error_path():
    injector = AsyncInjector()

    async def boom():
        raise RuntimeError('boom')

    injector.register(Foo, factory=boom)
    with pytest.raises(RuntimeError):
        await injector.resolve(Foo)


@pytest.mark.asyncio
async def test_async_injector_run_sync_computation():
    injector = AsyncInjector()
    injector.register(Foo, factory=lambda: Foo())

    def compute(foo: Inject[Foo]) -> Result[Exception, int]:
        return Result.success(1 if isinstance(foo, Foo) else 0)

    result = await injector.run(Computation.from_function(compute))
    assert result.unwrap() == 1


@pytest.mark.asyncio
async def test_async_injector_scope_context():
    injector = AsyncInjector()
    injector.register(Foo, factory=lambda: Foo())

    async with injector.scope():
        resolved = await injector.resolve(Foo)
        assert isinstance(resolved, Foo)


@pytest.mark.asyncio
async def test_async_injector_session_scope_context():
    injector = AsyncInjector()
    injector.register(Foo, factory=lambda: Foo())

    async with injector.session_scope():
        resolved = await injector.resolve(Foo)
        assert isinstance(resolved, Foo)

    async with injector.tenant_scope():
        resolved = await injector.resolve(Foo)
        assert isinstance(resolved, Foo)


@pytest.mark.asyncio
async def test_async_injector_resolve_dependency_variants():
    injector = AsyncInjector()
    injector.register(NameKey('service.foo'), factory=lambda: 'ok')

    assert await injector._resolve_dependency(NameKey('service.foo')) == 'ok'
    with pytest.raises(TypeError):
        await injector._resolve_dependency(object())
