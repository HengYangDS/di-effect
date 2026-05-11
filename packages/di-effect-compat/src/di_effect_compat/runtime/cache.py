"""Cache compatibility helpers for pure functions.

Responsibility: Provide cache primitives so memoization stays version-safe.
Usage: Use for memoizing small, pure function results.
Boundary: No cache eviction policy beyond the wrappers.
"""

# ============================================================================
# Imports
# ============================================================================

import importlib
from functools import lru_cache
from typing import Any
from typing import Callable
from typing import TypeVar
from typing import cast

# ============================================================================
# Types and Constants
# ============================================================================

_CacheCallable = TypeVar('_CacheCallable', bound=Callable[..., Any])
try:
    from functools import cache as _cache_impl
except ImportError:

    def _cache_impl(user_function: _CacheCallable) -> _CacheCallable:
        """Fallback ``cache`` implementation backed by ``lru_cache``."""
        return cast(_CacheCallable, lru_cache(maxsize=None)(user_function))


try:
    from functools import cached_property as _cached_property_base
except ImportError:
    try:
        _cached_property_base = cast(
            Any,
            __import__('backports.cached_property', fromlist=('cached_property',)),
        ).cached_property
    except ImportError as exc:
        raise ImportError('backports.cached_property is required on Python < 3.8') from exc

# ============================================================================
# Public API
# ============================================================================


def cache(user_function: _CacheCallable) -> _CacheCallable:
    """Return a memoized callable compatible across Python versions."""
    return cast(_CacheCallable, _cache_impl(user_function))


class cached_property(_cached_property_base):  # noqa: N801
    """Compatibility cached-property descriptor."""
