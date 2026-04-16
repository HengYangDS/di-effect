"""Integration test for AsyncInjector."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.injector.asyncio import AsyncInjector
from di_effect_core.markers.injection import Inject
from di_effect_core.result.base import Result
from tests._asyncio import run_async

# ============================================================================
# Helpers
# ============================================================================


class Repo:
    async def get(self):
        return 'ok'


async def _run_async_flow():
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


def test_async_flow():
    run_async(_run_async_flow())
