"""Integration test for AsyncInjector."""

# ============================================================================
# Imports
# ============================================================================

import asyncio

from di_effect_core.injector.variants.asyncio import AsyncInjector
from di_effect_core.markers.injection import Inject
from di_effect_core.result.base import Result

# ============================================================================
# Private Helpers
# ============================================================================


class Repo:
    async def get(self) -> str:
        return "ok"


async def _run_async_flow() -> None:
    """Run async flow."""
    injector = AsyncInjector()
    injector.register(Repo, Repo)

    async def handler(repo: Inject[Repo]) -> Result[Exception, str]:
        value = await repo.get()
        return Result.success(value)

    result = await injector.run(handler)
    assert result.unwrap() == "ok"


def _asyncio_run(coro: object) -> object:
    runner = getattr(asyncio, "run", None)
    if runner is not None:
        return runner(coro)
    loop = asyncio.new_event_loop()
    try:
        asyncio.set_event_loop(loop)
        return loop.run_until_complete(coro)
    finally:
        loop.close()
        asyncio.set_event_loop(None)


# ============================================================================
# Tests
# ============================================================================


def test_async_flow() -> None:
    _asyncio_run(_run_async_flow())
