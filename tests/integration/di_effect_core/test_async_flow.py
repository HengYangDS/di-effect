"""Integration test for AsyncInjector."""

# ============================================================================
# Imports
# ============================================================================

import asyncio

from di_effect_core.injector.variants.asyncio import AsyncInjector
from di_effect_core.markers.injection import Inject
from di_effect_core.result.base import Result
from tests._asyncio import run_async

# ============================================================================
# Private Helpers
# ============================================================================


class Repo:
    async def get(self) -> str:
        return 'ok'


async def _run_async_flow() -> None:
    """Run async flow."""
    injector = AsyncInjector()
    injector.register(Repo, Repo)

    async def handler(repo: Inject[Repo]) -> Result[Exception, str]:
        value = await repo.get()
        return Result.success(value)

    result = await injector.run(handler)
    assert result.unwrap() == 'ok'


# ============================================================================
# Tests
# ============================================================================


def test_async_flow() -> None:
    if hasattr(asyncio, 'run'):
        asyncio.run(_run_async_flow())
        return
    loop = asyncio.new_event_loop()
    try:
        asyncio.set_event_loop(loop)
        loop.run_until_complete(_run_async_flow())
    finally:
        loop.close()
        asyncio.set_event_loop(None)
