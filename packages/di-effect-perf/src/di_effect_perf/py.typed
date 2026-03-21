"""Parallel execution utilities.

Responsibility: Run CPU-bound work in parallel using pools.
Usage: Use to parallelize CPU-intensive tasks.
Boundary: Does not provide distributed execution.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Callable
from typing import Iterable
from typing import List
from typing import Optional
from typing import Sequence
from typing import cast

from di_effect_core.optional.core import optional
from di_effect_core.optional.core import optional_available
from di_effect_core.types import R
from di_effect_core.types import T

# ============================================================================
# Dependency Guard
# ============================================================================

_JOBLIB = optional('joblib')

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'parallel_map',
    'parallel_call',
    'parallel_chunks',
]

# ============================================================================
# Public API
# ============================================================================


def parallel_map(
    func: Callable[[T], R],
    items: Iterable[T],
    *,
    n_jobs: int = -1,
    backend: Optional[str] = None,
    prefer: Optional[str] = None,
) -> List[R]:
    """Map a function over items using joblib when available."""
    if optional_available(_JOBLIB):
        joblib = _JOBLIB.require('parallel_map')
        delayed = joblib.delayed
        parallel = joblib.Parallel(n_jobs=n_jobs, backend=backend, prefer=prefer)
        return cast(List[R], parallel(delayed(func)(item) for item in items))
    return [func(item) for item in items]


def parallel_call(
    funcs: Iterable[Callable[[], R]],
    *,
    n_jobs: int = -1,
    backend: Optional[str] = None,
    prefer: Optional[str] = None,
) -> List[R]:
    """Execute callables in parallel when joblib is available."""
    return parallel_map(_call_func, funcs, n_jobs=n_jobs, backend=backend, prefer=prefer)


def parallel_chunks(
    func: Callable[[Sequence[T]], R],
    chunks: Iterable[Sequence[T]],
    *,
    n_jobs: int = -1,
    backend: Optional[str] = None,
    prefer: Optional[str] = None,
) -> List[R]:
    """Execute a function across pre-chunked inputs in parallel when available."""
    return parallel_map(func, chunks, n_jobs=n_jobs, backend=backend, prefer=prefer)


# ============================================================================
# Private Helpers
# ============================================================================


def _call_func(func: Callable[[], R]) -> R:
    return func()
