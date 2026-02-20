"""Async concurrency utilities.

Responsibility: Coordinate bounded concurrency for awaitable collections.
Usage: Use to gather or map async work with explicit limits.
Boundary: Does not implement scheduling policies beyond simple limits.
"""

# ============================================================================
# Imports
# ============================================================================

import asyncio
from typing import Awaitable
from typing import Callable
from typing import Iterable
from typing import List
from typing import Sequence
from typing import TypeVar

from di_effect_core.types import T

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'gather_with_limit',
    'map_async',
]

# ============================================================================
# Types and Constants
# ============================================================================

U = TypeVar('U')

# ============================================================================
# Public API
# ============================================================================


async def gather_with_limit(coros: Iterable[Awaitable[T]], limit: int) -> List[T]:
    """Gather awaitables with a concurrency limit."""
    if limit <= 0:
        raise ValueError('limit must be positive')
    items = list(coros)
    if not items:
        return []
    semaphore = asyncio.Semaphore(limit)

    async def _guarded(coro: Awaitable[T]) -> T:
        async with semaphore:
            return await coro

    return list(await asyncio.gather(*[_guarded(coro) for coro in items]))


async def map_async(
    fn: Callable[[T], Awaitable[U]],
    items: Sequence[T],
    *,
    limit: int = 10,
) -> List[U]:
    """Apply an async function to items with bounded concurrency."""
    coros = [fn(item) for item in items]
    return list(await gather_with_limit(coros, limit=limit))
