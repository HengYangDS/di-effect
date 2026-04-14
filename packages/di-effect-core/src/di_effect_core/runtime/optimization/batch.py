"""Batching and concurrency controls.

Responsibility: Group tasks into batches and limit concurrency.
Usage: Use to improve throughput in async workflows.
Boundary: Does not schedule jobs.
"""

# ============================================================================
# Imports
# ============================================================================

import asyncio
import inspect
import threading
import weakref
from typing import Any
from typing import Awaitable
from typing import Callable
from typing import Iterable
from typing import List
from typing import Union
from typing import cast

from di_effect_core.result.base import Result
from di_effect_core.result.outcomes import Success
from di_effect_core.result.result_predicates import is_result_instance
from di_effect_core.result.safe import DEFAULT_SAFE_EXCEPTIONS
from di_effect_core.runtime.async_.loop_resources import get_loop_resource

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'BatchExecutor',
]

# ============================================================================
# Types and Constants
# ============================================================================

TaskFactory = Callable[[], Awaitable[Any]]
Task = Union[Awaitable[Any], TaskFactory]

# ============================================================================
# Public API
# ============================================================================


class BatchExecutor:
    """Batch executor for async tasks with concurrency control."""

    def __init__(self, max_concurrent: int = 10) -> None:
        """Initialize the executor.

        Args:
            max_concurrent (int): Maximum concurrent tasks per event loop.
        """
        self.max_concurrent = max_concurrent
        self._semaphores = weakref.WeakKeyDictionary()
        self._semaphores_lock = threading.Lock()
        self._stats = {
            'total': 0,
            'successful': 0,
            'failed': 0,
        }

    def _get_semaphore(self) -> asyncio.Semaphore:
        """Return semaphore.

        Returns:
            asyncio.Semaphore: Computed result.
        """
        return cast(
            asyncio.Semaphore,
            get_loop_resource(
                self._semaphores,
                self._semaphores_lock,
                lambda: asyncio.Semaphore(self.max_concurrent),
            ),
        )

    async def _call_task(self, task: Task) -> Any:
        """Return call task.

        Args:
            task (Task): Input task.

        Returns:
            Any: Computed result.
        """
        if callable(task):
            task_factory = cast(TaskFactory, task)
            value = task_factory()
        else:
            value = task
        if inspect.isawaitable(value):
            return await value
        return value

    async def execute_one(self, task: Task) -> Result[Exception, Any]:
        """Execute a single task under concurrency control.

        Args:
            task (Task): Awaitable task or callable returning an awaitable.

        Returns:
            Result[Exception, Any]: Result containing success value or captured exception.
        """
        async with self._get_semaphore():
            self._stats['total'] += 1
            try:
                value = await self._call_task(task)
                result = cast(
                    Result[Exception, Any],
                    value if is_result_instance(value) else Success(value),
                )
            except DEFAULT_SAFE_EXCEPTIONS as exc:
                result = cast(Result[Exception, Any], Result.failure(exc))

            if result.is_success():
                self._stats['successful'] += 1
            else:
                self._stats['failed'] += 1
            return result

    async def execute_all(
        self,
        tasks: Iterable[Task],
        fail_fast: bool = False,
    ) -> List[Result[Exception, Any]]:
        """Execute a batch of tasks.

        Args:
            tasks (Iterable[Task]): Iterable of tasks to execute.
            fail_fast (bool): Whether to stop on the first failure.

        Returns:
            List[Result[Exception, Any]]: List of task results.
        """
        if fail_fast:
            results: List[Result[Exception, Any]] = []
            for task in tasks:
                result = await self.execute_one(task)
                results.append(result)
                if result.is_failure():
                    break
            return results

        coros = [self.execute_one(task) for task in tasks]
        return cast(List[Result[Exception, Any]], await asyncio.gather(*coros))

    def get_stats(self) -> dict:
        """Return a copy of execution statistics.

        Returns:
            dict: Computed result.
        """
        return self._stats.copy()

    def reset_stats(self) -> None:
        """Reset execution statistics counters."""
        self._stats = {
            'total': 0,
            'successful': 0,
            'failed': 0,
        }
