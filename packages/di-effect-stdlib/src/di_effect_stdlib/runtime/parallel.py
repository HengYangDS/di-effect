"""Optional parallel execution helpers.

Responsibility: Provide optional joblib-backed parallel helpers for batchable pure work.
Usage: Use to parallelize CPU-oriented or chunked tasks when joblib is available.
Boundary: No distributed execution or runtime policy semantics.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from typing import Callable
from typing import Iterable
from typing import List
from typing import Optional
from typing import Sequence
from typing import cast

from di_effect_core.optional.core import optional_available
from di_effect_core.types import R
from di_effect_core.types import T
from di_effect_stdlib.dependencies import stdlib_optional_dependency
from di_effect_stdlib.registry import DEPENDENCY_JOBLIB

# ============================================================================
# Types and Constants
# ============================================================================

_JOBLIB = stdlib_optional_dependency(DEPENDENCY_JOBLIB)

# ============================================================================
# Public API
# ============================================================================


def available_cpu_count(*, fallback: int = 1) -> int:
    """Return logical CPUs available to this process, honoring CPU affinity when exposed."""
    affinity = getattr(os, 'sched_getaffinity', None)
    if callable(affinity):
        try:
            affinity_count = len(affinity(0))
        except (OSError, TypeError, ValueError):
            affinity_count = 0
        if affinity_count > 0:
            return affinity_count
    return os.cpu_count() or max(1, int(fallback or 1))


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
        joblib = _JOBLIB.require('stdlib.parallel')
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
