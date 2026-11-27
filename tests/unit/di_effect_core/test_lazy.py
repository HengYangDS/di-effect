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


def test_lazy_caches_none_and_retries_sync_failure() -> None:
    attempts = []

    def factory() -> object:
        attempts.append(True)
        if len(attempts) == 1:
            raise ValueError("resolution failed")
        return None

    lazy = Lazy(TypeKey(Service), factory)
    with pytest.raises(ValueError, match="resolution failed"):
        lazy.get()
    assert lazy.get() is None
    assert lazy.get() is None
    assert len(attempts) == 2


@pytest.mark.asyncio
async def test_lazy_shared_coroutine_failure_then_retry() -> None:
    attempts = []
    started = asyncio.Event()
    gate = asyncio.Event()
    failure = ValueError("resolution failed")
    service = Service()

    async def factory() -> object:
        attempts.append(True)
        if len(attempts) == 1:
            started.set()
            await gate.wait()
            raise failure
        return service

    lazy = Lazy(TypeKey(Service), factory, is_async=True)
    first = asyncio.create_task(lazy.aget())
    await started.wait()
    second = asyncio.create_task(lazy.aget())
    await asyncio.sleep(0)
    gate.set()
    assert await asyncio.gather(first, second, return_exceptions=True) == [failure, failure]
    assert await lazy.aget() is service
    assert await lazy.aget() is service
    assert len(attempts) == 2


@pytest.mark.asyncio
async def test_lazy_async_resolution_paths() -> None:
    created = []

    async def factory() -> object:
        await asyncio.sleep(0.01)
        created.append(True)
        return Service()

    lazy = Lazy(TypeKey(Service), factory, is_async=True)
    assert "unresolved" in repr(lazy)
    with pytest.raises(ContractError):
        lazy.get()
    with pytest.raises(ContractError):
        _ = lazy.value

    task = asyncio.create_task(lazy.aget())
    await asyncio.sleep(0)
    second = await lazy.aget()
    first = await task
    assert first is second
    assert first.value == 3
    assert lazy.value == 3
    assert "unresolved" not in repr(lazy)

    assert await lazy.aget() is first
    assert created


@pytest.mark.asyncio
async def test_lazy_aget_with_non_awaitable() -> None:
    lazy = Lazy(TypeKey(Service), Service, is_async=True)
    instance = await lazy.aget()
    assert instance.value == 3


@pytest.mark.asyncio
@pytest.mark.parametrize("already_resolved", [False, True])
async def test_lazy_aget_accepts_native_future(*, already_resolved: bool) -> None:
    loop = asyncio.get_running_loop()
    future = loop.create_future()
    service = Service()
    if already_resolved:
        future.set_result(service)
    else:
        loop.call_soon(future.set_result, service)
    lazy = Lazy(TypeKey(Service), lambda: future, is_async=True)

    assert await lazy is service
    assert await lazy.aget() is service
    assert lazy.value == service.value


@pytest.mark.asyncio
async def test_lazy_aget_accepts_general_awaitable() -> None:
    future = asyncio.get_running_loop().create_future()
    service = Service()
    future.set_result(service)

    class ServiceAwaitable:
        def __await__(self) -> object:
            return future.__await__()

    lazy = Lazy(TypeKey(Service), ServiceAwaitable, is_async=True)

    assert await lazy.aget() is service
    assert await lazy.aget() is service


@pytest.mark.asyncio
async def test_lazy_rejects_foreign_loop_future_without_poisoning_retry() -> None:
    foreign_loop = asyncio.new_event_loop()
    try:
        foreign = foreign_loop.create_future()
        local = asyncio.get_running_loop().create_future()
        service = Service()
        local.set_result(service)
        attempts = iter((foreign, local))
        lazy = Lazy(TypeKey(Service), lambda: next(attempts), is_async=True)

        with pytest.raises(ValueError, match="different loop"):
            await lazy.aget()
        assert not foreign.done()
        assert await lazy.aget() is service
    finally:
        foreign_loop.close()


@pytest.mark.asyncio
@pytest.mark.parametrize("failure", [ValueError, asyncio.CancelledError])
async def test_lazy_aget_retries_failed_native_future(failure: type[BaseException]) -> None:
    loop = asyncio.get_running_loop()
    first = loop.create_future()
    if failure is asyncio.CancelledError:
        first.cancel()
    else:
        first.set_exception(failure("resolution failed"))
    second = loop.create_future()
    service = Service()
    second.set_result(service)
    attempts = iter((first, second))
    lazy = Lazy(TypeKey(Service), lambda: next(attempts), is_async=True)

    with pytest.raises(failure):
        await lazy.aget()
    assert await lazy.aget() is service
    assert await lazy.aget() is service


@pytest.mark.asyncio
async def test_lazy_native_future_survives_one_waiter_cancellation() -> None:
    future = asyncio.get_running_loop().create_future()
    started = asyncio.Event()
    calls = []

    def factory() -> object:
        calls.append(True)
        started.set()
        return future

    lazy = Lazy(TypeKey(Service), factory, is_async=True)
    creator = asyncio.create_task(lazy.aget())
    await started.wait()
    follower = asyncio.create_task(lazy.aget())
    creator.cancel()
    with pytest.raises(asyncio.CancelledError):
        await creator
    assert not future.cancelled()

    service = Service()
    future.set_result(service)
    assert await follower is service
    assert await lazy.aget() is service
    assert calls == [True]


@pytest.mark.asyncio
async def test_lazy_aget_single_flight() -> None:
    created = []
    gate = asyncio.Event()

    async def factory() -> object:
        created.append(True)
        await gate.wait()
        return Service()

    lazy = Lazy(TypeKey(Service), factory, is_async=True)
    task_one = asyncio.create_task(lazy.aget())
    task_two = asyncio.create_task(lazy.aget())
    await asyncio.sleep(0)
    gate.set()
    first, second = await asyncio.gather(task_one, task_two)
    assert first is second
    assert len(created) == 1


@pytest.mark.asyncio
async def test_lazy_aget_waiter_cancellation_preserves_resolution() -> None:
    gate = asyncio.Event()
    started = asyncio.Event()

    async def factory() -> object:
        started.set()
        await gate.wait()
        return Service()

    lazy = Lazy(TypeKey(Service), factory, is_async=True)
    task = asyncio.create_task(lazy.aget())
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
    creator_task = asyncio.create_task(lazy.aget())
    await started.wait()
    follower_task = asyncio.create_task(lazy.aget())
    creator_task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await creator_task

    gate.set()
    resolved = await follower_task
    assert resolved.value == 3
    assert lazy.value == 3
