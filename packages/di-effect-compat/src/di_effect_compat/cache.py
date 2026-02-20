"""Cache compatibility helpers for pure functions.

Responsibility: Provide cache primitives so memoization stays version-safe.
Usage: Use for memoizing small, pure function results.
Boundary: No cache eviction policy beyond the wrappers.
"""

# ============================================================================
# Imports
# ============================================================================

from functools import lru_cache

# ============================================================================
# Dependency Guard
# ============================================================================

try:
    from functools import cache
except ImportError:
    cache = lru_cache(maxsize=None)

try:
    from functools import cached_property
except ImportError:
    try:
        from backports.cached_property import cached_property
    except ImportError as exc:
        raise ImportError('backports.cached_property is required on Python < 3.8') from exc

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'cache',
    'cached_property',
]
