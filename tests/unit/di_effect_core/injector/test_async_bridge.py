"""Tests that AsyncInjector keeps its event loop free and cancels siblings after a failure."""

# ============================================================================
# Imports
# ============================================================================

import asyncio
import gc
import threading
import time
from collections.abc import Awaitable

import pytest

import di_effect_core.concurrency.asyncio as concurrency_asyncio
from di_effect_core.injector.variants.asyncio import AsyncInjector
from di_effect_core.markers.injection import Inject
from di_effect_core.registry.scope import Scope
from di_effect_core.result.base import Result

# ============================================================================
# Private Helpers
# ============================================================================


class Built:
    """Records the thread that built it."""

    def __init__(self) -> None:
        self.thread = threading.get_ident()


def _build() -> Built:
    return Built()


async def _ticks_while(
    blocking: threading.Event,
    done: threading.Event,
    run: Awaitable[object],
) -> int:
    """Count 10 ms ticks of the loop between the two events of a blocking provider."""
    ticks = 0

    async def ticker() -> None:
        nonlocal ticks
        while not done.is_set():
            await asyncio.sleep(0.01)
            if blocking.is_set() and not done.is_set():
                ticks += 1

    task = asyncio.create_task(ticker())
    await asyncio.sleep(0)
    await run
    await task
    return ticks


# ============================================================================
# Tests
# ============================================================================


@pytest.mark.asyncio
async def test_registered_class_is_built_off_the_loop_thread() -> None:
    injector = AsyncInjector()
    injector.register(Built, scope=Scope.TRANSIENT)

    built = await injector.resolve(Built)

    assert isinstance(built, Built)
    assert built.thread != threading.get_ident()


@pytest.mark.asyncio
async def test_registered_provider_runs_off_the_loop_thread() -> None:
    injector = AsyncInjector()
    injector.register(Built, _build, scope=Scope.TRANSIENT)

    built = await injector.resolve(Built)

    assert isinstance(built, Built)
    assert built.thread != threading.get_ident()


@pytest.mark.asyncio
async def test_loop_keeps_running_while_a_synchronous_provider_blocks() -> None:
    blocking, done = threading.Event(), threading.Event()

    def slow() -> Built:
        blocking.set()
        time.sleep(0.2)
        done.set()
        return Built()

    injector = AsyncInjector()
    injector.register(Built, slow, scope=Scope.TRANSIENT)

    ticks = await _ticks_while(blocking, done, injector.resolve(Built))

    assert ticks >= 3


def test_concurrency_asyncio_public_surface_is_closed() -> None:
    names = sorted(vars(concurrency_asyncio))

    assert names == [
        "Callable",
        "TYPE_CHECKING",
        "_EVENT_LOOP_EXCEPTIONS",
        "__builtins__",
        "__cached__",
        "__doc__",
        "__file__",
        "__loader__",
        "__name__",
        "__package__",
        "__spec__",
        "asyncio",
        "get_event_loop_safe",
        "get_loop_resource",
        "threading",
    ]


class Fails:
    pass


class Slow:
    pass


@pytest.mark.asyncio
async def test_failure_cancels_sibling_resolutions_and_is_raised_itself() -> None:
    finished: list[str] = []

    async def fail() -> Fails:
        raise ValueError("boom")

    async def slow() -> Slow:
        await asyncio.sleep(0.1)
        finished.append("slow")
        return Slow()

    def compute(fails: Inject[Fails], slow: Inject[Slow]) -> Result[Exception, int]:
        return Result.success(1)

    injector = AsyncInjector()
    injector.register(Fails, fail, scope=Scope.TRANSIENT)
    injector.register(Slow, slow, scope=Scope.TRANSIENT)

    with pytest.raises(ValueError, match="boom"):
        await injector.run(compute)
    await asyncio.sleep(0.2)

    assert finished == []


class Shared:
    pass


@pytest.mark.asyncio
@pytest.mark.parametrize("scope", [Scope.SINGLETON, Scope.REQUEST])
async def test_a_cancelled_creator_leaves_its_waiters_to_build_the_instance(scope: Scope) -> None:
    built: list[str] = []

    async def fail() -> Fails:
        await asyncio.sleep(0.05)
        raise ValueError("boom")

    async def shared() -> Shared:
        await asyncio.sleep(0.2)
        built.append("shared")
        return Shared()

    def both(fails: Inject[Fails], shared: Inject[Shared]) -> Result[Exception, int]:
        return Result.success(1)

    def only(shared: Inject[Shared]) -> Result[Exception, int]:
        return Result.success(2)

    injector = AsyncInjector()
    injector.register(Fails, fail, scope=Scope.TRANSIENT)
    injector.register(Shared, shared, scope=scope)

    async with injector.scope():
        first = asyncio.create_task(injector.run(both))
        await asyncio.sleep(0.01)
        second = asyncio.create_task(injector.run(only))
        with pytest.raises(ValueError, match="boom"):
            await first
        outcome = await second

    assert outcome.unwrap() == 2
    assert built == ["shared"]


@pytest.mark.asyncio
async def test_every_failure_of_the_siblings_is_retrieved() -> None:
    reported: list[str] = []

    async def fail() -> Fails:
        raise ValueError("boom")

    async def also_fail() -> Slow:
        raise OSError("disk")

    def compute(fails: Inject[Fails], slow: Inject[Slow]) -> Result[Exception, int]:
        return Result.success(1)

    injector = AsyncInjector()
    injector.register(Fails, fail, scope=Scope.TRANSIENT)
    injector.register(Slow, also_fail, scope=Scope.TRANSIENT)
    loop = asyncio.get_running_loop()
    loop.set_exception_handler(lambda _loop, context: reported.append(str(context["message"])))
    try:
        with pytest.raises(ValueError, match="boom") as caught:
            await injector.run(compute)
        del caught
        gc.collect()
        await asyncio.sleep(0)
    finally:
        loop.set_exception_handler(None)

    assert reported == []
