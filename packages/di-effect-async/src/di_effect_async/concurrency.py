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
from typing import Dict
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
    """Gather awaitables with a concurrency limit.

    Args:
        coros: Iterable of awaitables to execute.
        limit: Maximum number of concurrent awaitables.
    Returns:
        Results in the same order as the input iterable.
    Raises:
        ValueError: When limit is not positive.
        Exception: Re-raises the first exception after awaiting all tasks.
    Notes:
        Awaitables are scheduled lazily to avoid holding all tasks in memory.
    """
    if limit <= 0:
        raise ValueError('limit must be positive')
    iterator = iter(coros)
    pending = set()
    task_index = {}
    results: Dict[int, T] = {}
    first_exception = None
    total = 0
    exhausted = False

    def _schedule_next() -> bool:
        nonlocal total, exhausted
        try:
            coro = next(iterator)
        except StopIteration:
            exhausted = True
            return False
        task = asyncio.ensure_future(coro)
        task_index[task] = total
        pending.add(task)
        total += 1
        return True

    def _cancel_pending() -> None:
        for task in pending:
            task.cancel()

    try:
        for _ in range(limit):
            if not _schedule_next():
                break

        if not pending:
            return []

        while pending:
            done, pending = await asyncio.wait(pending, return_when=asyncio.FIRST_COMPLETED)
            for task in done:
                index = task_index.pop(task)
                try:
                    results[index] = task.result()
                except BaseException as exc:
                    if first_exception is None:
                        first_exception = exc
            while not exhausted and len(pending) < limit:
                if not _schedule_next():
                    break
    except BaseException:
        _cancel_pending()
        raise

    if first_exception is not None:
        raise first_exception
    return [results[i] for i in range(total)]


async def map_async(
    fn: Callable[[T], Awaitable[U]],
    items: Sequence[T],
    *,
    limit: int = 10,
) -> List[U]:
    """Apply an async function to items with bounded concurrency.

    Args:
        fn: Async function to apply.
        items: Input values to transform.
        limit: Maximum number of concurrent tasks.
    Returns:
        Results in the same order as the input items.
    """
    coros = (fn(item) for item in items)
    return await gather_with_limit(coros, limit=limit)
