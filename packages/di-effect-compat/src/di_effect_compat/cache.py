"""Cache compatibility helpers for pure functions.

Responsibility: Provide cache primitives so memoization stays version-safe.
Usage: Use for memoizing small, pure function results.
Boundary: No cache eviction policy beyond the wrappers.
"""

# ============================================================================
# Imports
# ============================================================================

from functools import lru_cache
from importlib import import_module
from typing import Any
from typing import Callable
from typing import TypeVar
from typing import cast

# ============================================================================
# Dependency Guard
# ============================================================================

try:
    from functools import cache
except ImportError:
    _CacheCallable = TypeVar('_CacheCallable', bound=Callable[..., Any])

    def cache(user_function: _CacheCallable) -> _CacheCallable:
        """Fallback ``cache`` implementation backed by ``lru_cache``.

        Args:
            user_function (_CacheCallable): Callable to memoize.

        Returns:
            _CacheCallable: Memoized callable with unbounded cache size.
        """
        return cast(_CacheCallable, lru_cache(maxsize=None)(user_function))


try:
    from functools import cached_property as functools_cached_property
except ImportError:
    try:
        backports_cached_property = cast(
            Any,
            import_module('backports.cached_property'),
        ).cached_property
    except ImportError as exc:
        raise ImportError('backports.cached_property is required on Python < 3.8') from exc
    cached_property = backports_cached_property
else:
    cached_property = functools_cached_property

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'cache',
    'cached_property',
]
