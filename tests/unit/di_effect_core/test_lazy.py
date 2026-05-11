"""Tests for Lazy."""

# ============================================================================
# Imports
# ============================================================================

import asyncio

import pytest

from di_effect_core.exceptions.configuration.violation import ContractError
from di_effect_core.keys.core import TypeKey
from di_effect_core.runtime.lazy import Lazy

# ============================================================================
# Private Helpers
# ============================================================================


class Service:
    def __init__(self) -> None:
        self.value = 3

    def add(self, x: object) -> object:
        return self.value + x


# ============================================================================
# Tests
# ============================================================================


def test_lazy_get_and_attr() -> None:
    created = []

    def factory() -> object:
        created.append(True)
        return Service()

    lazy = Lazy(TypeKey(Service), factory)
    assert lazy.get().value == 3
    assert lazy.add(2) == 5
    assert lazy.add(1) == 4
    assert len(created) == 1


@pytest.mark.asyncio
async def test_lazy_async_resolution_paths() -> None:
    created = []

    async def factory() -> object:
        await asyncio.sleep(0.01)
        created.append(True)
        return Service()

    lazy = Lazy(TypeKey(Service), factory, is_async=True)
    assert 'unresolved' in repr(lazy)
    with pytest.raises(ContractError):
        lazy.get()
    with pytest.raises(ContractError):
        _ = lazy.value

    task_factory = asyncio.create_task if hasattr(asyncio, 'create_task') else asyncio.ensure_future
    task = task_factory(lazy.aget())
    await asyncio.sleep(0)
    second = await lazy.aget()
    first = await task
    assert first is second
    assert first.value == 3
    assert lazy.value == 3
    assert 'unresolved' not in repr(lazy)

    assert await lazy.aget() is first
    assert created


@pytest.mark.asyncio
async def test_lazy_aget_with_non_awaitable() -> None:
    lazy = Lazy(TypeKey(Service), Service, is_async=True)
    instance = await lazy.aget()
    assert instance.value == 3


@pytest.mark.asyncio
async def test_lazy_aget_single_flight() -> None:
    created = []
    gate = asyncio.Event()

    async def factory() -> object:
        created.append(True)
        await gate.wait()
        return Service()

    lazy = Lazy(TypeKey(Service), factory, is_async=True)
    task_factory = asyncio.create_task if hasattr(asyncio, 'create_task') else asyncio.ensure_future
    task_one = task_factory(lazy.aget())
    task_two = task_factory(lazy.aget())
    await asyncio.sleep(0)
    gate.set()
    first, second = await asyncio.gather(task_one, task_two)
    assert first is second
    assert len(created) == 1


@pytest.mark.asyncio
async def test_lazy_aget_cancellation_resets_pending() -> None:
    gate = asyncio.Event()
    started = asyncio.Event()

    async def factory() -> object:
        started.set()
        await gate.wait()
        return Service()

    lazy = Lazy(TypeKey(Service), factory, is_async=True)
    task_factory = asyncio.create_task if hasattr(asyncio, 'create_task') else asyncio.ensure_future
    task = task_factory(lazy.aget())
    await started.wait()
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task

    gate.set()
    resolved = await lazy.aget()
    assert resolved.value == 3


@pytest.mark.asyncio
async def test_lazy_aget_creator_cancelled_still_sets_instance() -> None:
    gate = asyncio.Event()
    started = asyncio.Event()

    async def factory() -> object:
        started.set()
        await gate.wait()
        return Service()

    lazy = Lazy(TypeKey(Service), factory, is_async=True)
    task_factory = asyncio.create_task if hasattr(asyncio, 'create_task') else asyncio.ensure_future
    creator_task = task_factory(lazy.aget())
    await started.wait()
    follower_task = task_factory(lazy.aget())
    creator_task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await creator_task

    gate.set()
    resolved = await follower_task
    assert resolved.value == 3
    assert lazy.value == 3
