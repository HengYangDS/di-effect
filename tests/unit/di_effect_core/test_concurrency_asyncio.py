"""Tests for ``di_effect_core.concurrency.asyncio``."""

# ============================================================================
# Imports
# ============================================================================

import asyncio
import threading
import weakref
from typing import NoReturn

import pytest

import di_effect_core.concurrency.asyncio as concurrency_asyncio_module

# ============================================================================
# Private Helpers
# ============================================================================


class _Loop:
    pass


# ============================================================================
# Tests
# ============================================================================


def test_get_event_loop_safe_prefers_running(monkeypatch: pytest.MonkeyPatch) -> None:
    sentinel = object()
    if hasattr(asyncio, "get_running_loop"):
        monkeypatch.setattr(asyncio, "get_running_loop", lambda: sentinel)
    else:
        monkeypatch.setattr(asyncio, "get_running_loop", lambda: sentinel, raising=False)
    monkeypatch.setattr(asyncio, "get_event_loop", object)
    assert concurrency_asyncio_module.get_event_loop_safe() is sentinel


def test_get_event_loop_safe_falls_back(monkeypatch: pytest.MonkeyPatch) -> None:
    sentinel = object()
    if hasattr(asyncio, "get_running_loop"):
        monkeypatch.setattr(
            asyncio,
            "get_running_loop",
            lambda: (_ for _ in ()).throw(AttributeError()),
        )
    else:
        monkeypatch.setattr(
            asyncio,
            "get_running_loop",
            lambda: (_ for _ in ()).throw(AttributeError()),
            raising=False,
        )
    monkeypatch.setattr(asyncio, "get_event_loop", lambda: sentinel)
    assert concurrency_asyncio_module.get_event_loop_safe() is sentinel


def test_get_loop_resource_reuses_loop_local_value(monkeypatch: pytest.MonkeyPatch) -> None:
    loop = _Loop()
    resources = weakref.WeakKeyDictionary()
    lock = threading.Lock()
    created = []

    def factory() -> object:
        value = object()
        created.append(value)
        return value

    monkeypatch.setattr(concurrency_asyncio_module, "get_event_loop_safe", lambda: loop)

    first = concurrency_asyncio_module.get_loop_resource(resources, lock, factory)
    second = concurrency_asyncio_module.get_loop_resource(resources, lock, factory)

    assert first is second
    assert created == [first]


@pytest.mark.asyncio
async def test_gather_with_limit_respects_limit() -> None:
    active = 0
    max_active = 0
    lock = asyncio.Lock()

    async def worker() -> int:
        nonlocal active, max_active
        async with lock:
            active += 1
            max_active = max(max_active, active)
        await asyncio.sleep(0.01)
        async with lock:
            active -= 1
        return 1

    results = await concurrency_asyncio_module.gather_with_limit(
        [worker() for _ in range(5)],
        limit=2,
    )
    assert results == [1, 1, 1, 1, 1]
    assert max_active <= 2


@pytest.mark.asyncio
async def test_map_async_preserves_order() -> None:
    async def fn(value: int) -> int:
        await asyncio.sleep(0.001)
        return value * 2

    results = await concurrency_asyncio_module.map_async(fn, [1, 2, 3], limit=2)
    assert results == [2, 4, 6]


@pytest.mark.asyncio
async def test_gather_with_limit_empty_returns_empty() -> None:
    results = await concurrency_asyncio_module.gather_with_limit([], limit=2)
    assert results == []


@pytest.mark.asyncio
async def test_gather_with_limit_rejects_invalid_limit() -> None:
    with pytest.raises(ValueError):
        await concurrency_asyncio_module.gather_with_limit([], limit=0)


@pytest.mark.asyncio
async def test_gather_with_limit_accepts_future() -> None:
    loop = concurrency_asyncio_module.get_event_loop_safe()
    future: asyncio.Future[int] = loop.create_future()
    future.set_result(42)
    results = await concurrency_asyncio_module.gather_with_limit([future], limit=1)
    assert results == [42]


@pytest.mark.asyncio
@pytest.mark.parametrize("limit", [1, 2])
@pytest.mark.parametrize("ready", [False, True])
async def test_gather_preserves_repeated_future_positions(limit: int, *, ready: bool) -> None:
    loop = asyncio.get_running_loop()
    future: asyncio.Future[int] = loop.create_future()
    if ready:
        future.set_result(42)
    else:
        loop.call_soon(future.set_result, 42)
    results = await concurrency_asyncio_module.gather_with_limit([future, future], limit=limit)
    assert results == [42, 42]


@pytest.mark.asyncio
async def test_gather_with_limit_waits_for_all_on_error() -> None:
    started: list[str] = []
    finished: list[str] = []

    async def worker(name: str, *, fail: bool = False) -> str:
        started.append(name)
        await asyncio.sleep(0)
        finished.append(name)
        if fail:
            raise RuntimeError("boom")
        return name

    coros = [worker("a"), worker("b", fail=True), worker("c")]
    with pytest.raises(RuntimeError):
        await concurrency_asyncio_module.gather_with_limit(coros, limit=2)
    assert set(started) == {"a", "b", "c"}
    assert set(finished) == {"a", "b", "c"}


@pytest.mark.asyncio
async def test_batch_execute_one_and_all() -> None:
    executor = concurrency_asyncio_module.BatchExecutor(max_concurrent=2)

    async def ok() -> int:
        return 1

    async def boom() -> NoReturn:
        raise ValueError("boom")

    result = await executor.execute_one(ok)
    assert result.is_success()
    assert result.unwrap() == 1

    failed = await executor.execute_one(boom)
    assert failed.is_failure()

    tasks = [ok, boom, ok]
    results = await executor.execute_all(tasks, fail_fast=True)
    assert len(results) == 2
    assert results[0].is_success()
    assert results[1].is_failure()

    await executor.execute_all([ok, asyncio.sleep(0, result=2)])
    stats = executor.get_stats()
    assert stats["total"] >= 4


@pytest.mark.asyncio
async def test_batch_execute_all_no_fail_fast_break_and_reset() -> None:
    executor = concurrency_asyncio_module.BatchExecutor(max_concurrent=2)

    async def ok() -> int:
        return 1

    def sync_value() -> int:
        return 2

    results = await executor.execute_all([ok, sync_value], fail_fast=True)
    assert len(results) == 2
    assert all(result.is_success() for result in results)

    executor.reset_stats()
    stats = executor.get_stats()
    assert stats == {"total": 0, "successful": 0, "failed": 0}


@pytest.mark.asyncio
async def test_batch_executor_loop_fallback(monkeypatch: pytest.MonkeyPatch) -> None:
    executor = concurrency_asyncio_module.BatchExecutor(max_concurrent=1)
    loop = asyncio.get_event_loop()
    if hasattr(asyncio, "get_running_loop"):
        monkeypatch.setattr(
            asyncio,
            "get_running_loop",
            lambda: (_ for _ in ()).throw(AttributeError()),
        )
    monkeypatch.setattr(asyncio, "get_event_loop", lambda: loop)

    async def ok() -> int:
        return 1

    result = await executor.execute_one(ok)
    assert result.is_success()


def test_bulkhead_sync() -> None:
    @concurrency_asyncio_module.bulkhead(max_concurrent=2)
    def add(value: int) -> int:
        return value + 1

    assert add(1) == 2


@pytest.mark.asyncio
async def test_bulkhead_async() -> None:
    @concurrency_asyncio_module.bulkhead(max_concurrent=2)
    async def add(value: int) -> int:
        await asyncio.sleep(0)
        return value + 1

    assert await add(1) == 2


@pytest.mark.asyncio
async def test_bulkhead_async_loop_fallback(monkeypatch: pytest.MonkeyPatch) -> None:
    loop = asyncio.get_event_loop()
    if hasattr(asyncio, "get_running_loop"):
        monkeypatch.setattr(
            asyncio,
            "get_running_loop",
            lambda: (_ for _ in ()).throw(AttributeError()),
        )
    monkeypatch.setattr(asyncio, "get_event_loop", lambda: loop)

    @concurrency_asyncio_module.bulkhead(max_concurrent=1)
    async def add(value: int) -> int:
        return value + 1

    assert await add(1) == 2
    assert await add(2) == 3


@pytest.mark.asyncio
@pytest.mark.parametrize("cancel_child", [False, True])
async def test_gather_cancellation_waits_for_refilled_task_cleanup(cancel_child: bool) -> None:
    started = asyncio.Event()
    cleaning = {name: asyncio.Event() for name in ("seeded", "refilled")}
    release = asyncio.Event()
    children: dict[str, asyncio.Task[int]] = {}

    async def worker(name: str) -> int:
        task = asyncio.current_task()
        assert task is not None
        children[name] = task
        if name == "refilled":
            started.set()
        try:
            await asyncio.Event().wait()
        finally:
            cleaning[name].set()
            await release.wait()
        return 1

    immediate: asyncio.Future[int] = asyncio.get_running_loop().create_future()
    immediate.set_result(0)
    group = asyncio.create_task(
        concurrency_asyncio_module.gather_with_limit(
            (immediate, worker("seeded"), worker("refilled")), limit=2
        )
    )
    try:
        await started.wait()
        (children["seeded"] if cancel_child else group).cancel()
        await cleaning["seeded"].wait()
        if cancel_child:
            release.set()
        else:
            await asyncio.sleep(0)
            assert not group.done()
            assert cleaning["refilled"].is_set()
            release.set()
        with pytest.raises(asyncio.CancelledError):
            await group
        assert all(child.done() for child in children.values())
        assert cleaning["refilled"].is_set()
    finally:
        release.set()
        for child in children.values():
            child.cancel()
        group.cancel()
        await asyncio.gather(group, *children.values(), return_exceptions=True)
