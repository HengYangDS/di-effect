"""Parallel execution helpers for workflow support.

Responsibility: run independent tasks with stable result ordering.
Usage: import from workflow runtimes that need small ordered parallel maps.
Boundary: in-memory execution orchestration only.
"""

# ============================================================================
# Imports
# ============================================================================

from concurrent.futures import ThreadPoolExecutor
from typing import Callable
from typing import List
from typing import Sequence
from typing import TypeVar

# ============================================================================
# Types and Constants
# ============================================================================

_T = TypeVar('_T')
_R = TypeVar('_R')

# ============================================================================
# Public API
# ============================================================================


def map_ordered_tasks(
    tasks: Sequence[_T],
    *,
    runner: Callable[[_T], _R],
    workers: int = 1,
) -> List[_R]:
    """Return runner results in input order, even when executed in parallel."""
    task_list = list(tasks)
    worker_count = max(1, int(workers or 1))
    if worker_count == 1 or len(task_list) <= 1:
        return [runner(task) for task in task_list]
    with ThreadPoolExecutor(max_workers=worker_count) as executor:
        return list(executor.map(runner, task_list))
