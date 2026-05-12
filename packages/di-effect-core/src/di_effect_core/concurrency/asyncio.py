"""Async coordination utilities for core runtime.

Responsibility: Coordinate bounded async execution, loop-scoped resources, and concurrency guards.
Usage: Use when coordinating async work, batching tasks, or moving sync work onto the event loop executor.
Boundary: No DI semantics or business logic.
"""

# ============================================================================
# Imports
# ============================================================================

import asyncio
import contextvars
import functools
import inspect
import threading
import weakref
from typing import Awaitable
from typing import Callable
from typing import Dict
from typing import Iterable
from typing import Iterator
from typing import List
from typing import Optional
from typing import Sequence
from typing import Set
from typing import Tuple
from typing import TypeVar
from typing import Union
from typing import cast

from di_effect_compat.runtime.attrs import field
from di_effect_compat.runtime.attrs import mutable
from di_effect_core.result.base import Result
from di_effect_core.result.outcomes import Success
from di_effect_core.result.predicates import is_result_instance
from di_effect_core.result.safe import DEFAULT_SAFE_EXCEPTIONS
from di_effect_core.runtime.wrapping import wraps_async_or_sync
from di_effect_core.types import T

# ============================================================================
# Types and Constants
# ============================================================================

_EVENT_LOOP_EXCEPTIONS = (AttributeError, RuntimeError)
_U = TypeVar('_U')
_TaskFactory = Callable[[], Awaitable[object]]
_Task = Union[Awaitable[object], _TaskFactory]

# ============================================================================
# Public API
# ============================================================================


def get_event_loop_safe() -> asyncio.AbstractEventLoop:
    """Return an event loop suitable for the current context."""
    try:
        return asyncio.get_running_loop()
    except _EVENT_LOOP_EXCEPTIONS:
        return asyncio.get_event_loop()


async def run_sync_callable(func: Callable[..., T], *args: object, **kwargs: object) -> T:
    """Run a sync callable in the default executor."""
    loop = get_event_loop_safe()
    bound = functools.partial(func, *args, **kwargs)
    context = contextvars.copy_context()
    return await loop.run_in_executor(None, context.run, bound)


def get_loop_resource(
    resources: 'weakref.WeakKeyDictionary',
    lock: threading.Lock,
    factory: Callable[[], object],
) -> object:
    """Get or create a loop-local resource stored in a WeakKeyDictionary."""
    loop = get_event_loop_safe()
    with lock:
        resource = resources.get(loop)
        if resource is None:
            resource = factory()
            resources[loop] = resource
    return resource


async def gather_with_limit(coros: Iterable[Awaitable[T]], limit: int) -> List[T]:
    """Gather awaitables with a concurrency limit."""
    if limit <= 0:
        raise ValueError('limit must be positive')
    iterator = iter(coros)
    pending: Set['asyncio.Future[T]'] = set()
    task_index: Dict['asyncio.Future[T]', int] = {}
    results: Dict[int, T] = {}
    try:
        total, exhausted = _seed_pending(iterator, pending, task_index, limit)
        if not pending:
            return []
        total, first_exception = await _drain_pending(
            iterator=iterator,
            pending=pending,
            task_index=task_index,
            results=results,
            limit=limit,
            total=total,
            exhausted=exhausted,
        )
    except BaseException:
        _cancel_pending(pending)
        raise

    _raise_first_exception(first_exception)
    return _build_results(results, total)


async def map_async(
    fn: Callable[[T], Awaitable[_U]],
    items: Sequence[T],
    *,
    limit: int = 10,
) -> List[_U]:
    """Apply an async function to items with bounded concurrency."""
    coros = (fn(item) for item in items)
    return await gather_with_limit(coros, limit=limit)


@mutable
class BatchExecutor:
    """Batch executor for async tasks with concurrency control."""

    max_concurrent: int = 10
    _semaphores: weakref.WeakKeyDictionary = field(factory=weakref.WeakKeyDictionary, init=False)
    _semaphores_lock: threading.Lock = field(factory=threading.Lock, init=False)
    _stats: Dict[str, int] = field(
        init=False,
        factory=lambda: {
            'total': 0,
            'successful': 0,
            'failed': 0,
        },
    )

    def _get_semaphore(self) -> asyncio.Semaphore:
        """Return the active loop-local semaphore."""
        return cast(
            asyncio.Semaphore,
            get_loop_resource(
                self._semaphores,
                self._semaphores_lock,
                lambda: asyncio.Semaphore(self.max_concurrent),
            ),
        )

    async def _call_task(self, task: _Task) -> object:
        """Resolve a task factory or awaitable into a result."""
        if callable(task):
            task_factory = cast(_TaskFactory, task)
            value = task_factory()
        else:
            value = task
        if inspect.isawaitable(value):
            return await value
        return value

    async def execute_one(self, task: _Task) -> Result[Exception, object]:
        """Execute a single task under concurrency control."""
        async with self._get_semaphore():
            self._stats['total'] += 1
            try:
                value = await self._call_task(task)
                result = cast(
                    'Result[Exception, object]',
                    value if is_result_instance(value) else Success(value),
                )
            except DEFAULT_SAFE_EXCEPTIONS as exc:
                result = cast('Result[Exception, object]', Result.failure(exc))

            if result.is_success():
                self._stats['successful'] += 1
            else:
                self._stats['failed'] += 1
            return result

    async def execute_all(
        self,
        tasks: Iterable[_Task],
        fail_fast: bool = False,
    ) -> List[Result[Exception, object]]:
        """Execute a batch of tasks."""
        if fail_fast:
            results = []
            for task in tasks:
                result = await self.execute_one(task)
                results.append(result)
                if result.is_failure():
                    break
            return results

        coros = [self.execute_one(task) for task in tasks]
        return await asyncio.gather(*coros)

    def get_stats(self) -> dict:
        """Return a copy of execution statistics."""
        return self._stats.copy()

    def reset_stats(self) -> None:
        """Reset execution statistics counters."""
        self._stats = {
            'total': 0,
            'successful': 0,
            'failed': 0,
        }


def bulkhead(max_concurrent: int) -> Callable:
    """Limit concurrent executions via a sync/async bulkhead."""
    sync_semaphore = threading.Semaphore(max_concurrent)
    async_semaphores = weakref.WeakKeyDictionary()
    async_semaphores_lock = threading.Lock()

    def get_async_semaphore() -> asyncio.Semaphore:
        return cast(
            asyncio.Semaphore,
            get_loop_resource(
                async_semaphores,
                async_semaphores_lock,
                lambda: asyncio.Semaphore(max_concurrent),
            ),
        )

    def decorator(func: Callable) -> Callable:
        async def async_handler(*args: object, **kwargs: object) -> object:
            async with get_async_semaphore():
                return await func(*args, **kwargs)

        def sync_handler(*args: object, **kwargs: object) -> object:
            with sync_semaphore:
                return func(*args, **kwargs)

        return wraps_async_or_sync(
            func,
            async_handler=async_handler,
            sync_handler=sync_handler,
            feature='runtime.bulkhead',
        )

    return decorator


# ============================================================================
# Private Helpers
# ============================================================================


def _schedule_next(
    iterator: Iterator[Awaitable[T]],
    pending: Set['asyncio.Future[T]'],
    task_index: Dict['asyncio.Future[T]', int],
    total: int,
) -> Tuple[bool, int]:
    try:
        coro = next(iterator)
    except StopIteration:
        return False, total
    task = asyncio.ensure_future(coro)
    task_index[task] = total
    pending.add(task)
    return True, total + 1


def _seed_pending(
    iterator: Iterator[Awaitable[T]],
    pending: Set['asyncio.Future[T]'],
    task_index: Dict['asyncio.Future[T]', int],
    limit: int,
) -> Tuple[int, bool]:
    total = 0
    exhausted = False
    for _ in range(limit):
        scheduled, total = _schedule_next(iterator, pending, task_index, total)
        if not scheduled:
            exhausted = True
            break
    return total, exhausted


async def _drain_pending(
    *,
    iterator: Iterator[Awaitable[T]],
    pending: Set['asyncio.Future[T]'],
    task_index: Dict['asyncio.Future[T]', int],
    results: Dict[int, T],
    limit: int,
    total: int,
    exhausted: bool,
) -> Tuple[int, Optional[BaseException]]:
    first_exception = None
    while pending:
        done, pending = await asyncio.wait(pending, return_when=asyncio.FIRST_COMPLETED)
        first_exception = _collect_done(done, task_index, results, first_exception)
        if exhausted:
            continue
        total, exhausted = _fill_pending(iterator, pending, task_index, limit, total)
    return total, first_exception


def _collect_done(
    done: Set['asyncio.Future[T]'],
    task_index: Dict['asyncio.Future[T]', int],
    results: Dict[int, T],
    first_exception: Optional[BaseException],
) -> Optional[BaseException]:
    for task in done:
        index = task_index.pop(task)
        try:
            results[index] = task.result()
        except Exception as exc:  # noqa: BLE001
            if first_exception is None:
                first_exception = exc
    return first_exception


def _fill_pending(
    iterator: Iterator[Awaitable[T]],
    pending: Set['asyncio.Future[T]'],
    task_index: Dict['asyncio.Future[T]', int],
    limit: int,
    total: int,
) -> Tuple[int, bool]:
    exhausted = False
    while len(pending) < limit:
        scheduled, total = _schedule_next(iterator, pending, task_index, total)
        if not scheduled:
            exhausted = True
            break
    return total, exhausted


def _cancel_pending(pending: Iterable['asyncio.Future[T]']) -> None:
    for task in pending:
        task.cancel()


def _raise_first_exception(first_exception: Optional[BaseException]) -> None:
    if first_exception is not None:
        raise first_exception


def _build_results(results: Dict[int, T], total: int) -> List[T]:
    return [results[index] for index in range(total)]
