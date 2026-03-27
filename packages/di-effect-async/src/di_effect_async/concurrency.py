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
        coros (Iterable[Awaitable[T]]): Iterable of awaitables to execute.
        limit (int): Maximum number of concurrent awaitables.

    Returns:
        List[T]: Results in the same order as the input iterable.

    Raises:
        BaseException: Re-raises cancellations or base exceptions from pending tasks.
        ValueError: When limit is not positive.

    Notes:
        Awaitables are scheduled lazily to avoid holding all tasks in memory.
        Exceptions raised by awaitables are re-raised after draining tasks.
    """
    if limit <= 0:
        raise ValueError('limit must be positive')
    iterator = iter(coros)
    pending = set()
    task_index = {}
    results: Dict[int, T] = {}
    try:
        total, exhausted = _seed_pending(iterator, pending, task_index, limit)
        if not pending:
            return []
        total, first_exception = await _drain_pending(
            iterator,
            pending,
            task_index,
            results,
            limit,
            total,
            exhausted,
        )
    except BaseException:
        _cancel_pending(pending)
        raise

    _raise_first_exception(first_exception)
    return _build_results(results, total)


async def map_async(
    fn: Callable[[T], Awaitable[U]],
    items: Sequence[T],
    *,
    limit: int = 10,
) -> List[U]:
    """Apply an async function to items with bounded concurrency.

    Args:
        fn (Callable[[T], Awaitable[U]]): Async function to apply.
        items (Sequence[T]): Input values to transform.
        limit (int): Maximum number of concurrent tasks.

    Returns:
        List[U]: Results in the same order as the input items.
    """
    coros = (fn(item) for item in items)
    return await gather_with_limit(coros, limit=limit)


# ============================================================================
# Private Helpers
# ============================================================================


def _schedule_next(iterator, pending, task_index, total):
    try:
        coro = next(iterator)
    except StopIteration:
        return False, total
    task = asyncio.ensure_future(coro)
    task_index[task] = total
    pending.add(task)
    return True, total + 1


def _seed_pending(iterator, pending, task_index, limit):
    total = 0
    exhausted = False
    for _ in range(limit):
        scheduled, total = _schedule_next(iterator, pending, task_index, total)
        if not scheduled:
            exhausted = True
            break
    return total, exhausted


async def _drain_pending(
    iterator,
    pending,
    task_index,
    results,
    limit,
    total,
    exhausted,
):
    first_exception = None
    while pending:
        done, pending = await asyncio.wait(pending, return_when=asyncio.FIRST_COMPLETED)
        first_exception = _collect_done(done, task_index, results, first_exception)
        if exhausted:
            continue
        total, exhausted = _fill_pending(iterator, pending, task_index, limit, total)
    return total, first_exception


def _collect_done(done, task_index, results, first_exception):
    for task in done:
        index = task_index.pop(task)
        try:
            results[index] = task.result()
        except Exception as exc:  # noqa: BLE001
            if first_exception is None:
                first_exception = exc
    return first_exception


def _fill_pending(iterator, pending, task_index, limit, total):
    exhausted = False
    while len(pending) < limit:
        scheduled, total = _schedule_next(iterator, pending, task_index, total)
        if not scheduled:
            exhausted = True
            break
    return total, exhausted


def _cancel_pending(pending):
    for task in pending:
        task.cancel()


def _raise_first_exception(first_exception) -> None:
    if first_exception is not None:
        raise first_exception


def _build_results(results: Dict[int, T], total: int) -> List[T]:
    return [results[i] for i in range(total)]
