"""Async Injector example with concurrent dependency resolution."""

# ============================================================================
# Imports
# ============================================================================

import asyncio
from typing import Awaitable
from typing import List

from di_effect_core.injector.asyncio import AsyncInjector
from di_effect_core.markers.injection import Inject
from di_effect_core.result.base import Result

# ============================================================================
# Helpers
# ============================================================================


class PriceFeed:
    def __init__(self, prices: List[float]) -> None:
        self.prices = prices


class RiskModel:
    def __init__(self, limit: float) -> None:
        self.limit = limit


async def build_price_feed() -> PriceFeed:
    await asyncio.sleep(0.01)
    return PriceFeed([101.0, 103.5, 99.2])


async def build_risk_model() -> RiskModel:
    await asyncio.sleep(0.01)
    return RiskModel(limit=0.02)


async def score_trade(feed: Inject[PriceFeed], model: Inject[RiskModel]) -> Result[Exception, str]:
    avg = sum(feed.prices) / float(len(feed.prices))
    return Result.success(f'avg={avg:.2f} limit={model.limit:.2f}')


async def build_async_di_demo() -> Result:
    injector = AsyncInjector()
    injector.register(PriceFeed, build_price_feed)
    injector.register(RiskModel, build_risk_model)
    return await injector.run(score_trade)


def _run_async(coro: Awaitable[Result]) -> Result:
    """Internal helper for run async."""
    runner = getattr(asyncio, 'run', None)
    if runner is not None:
        return runner(coro)
    loop = asyncio.new_event_loop()
    try:
        asyncio.set_event_loop(loop)
        return loop.run_until_complete(coro)
    finally:
        loop.close()
        asyncio.set_event_loop(None)


def run_demo() -> Result:
    return _run_async(build_async_di_demo())


# ============================================================================
# Main
# ============================================================================

if __name__ == '__main__':
    run_demo()
