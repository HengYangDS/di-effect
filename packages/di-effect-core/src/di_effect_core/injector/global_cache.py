"""Global cache slots for injector reuse.

Responsibility: Provide shared cache storage across injectors so reuse stays efficient.
Usage: Use for optional cross-injector caching.
Boundary: No persistence or eviction policy.
"""

# ============================================================================
# Imports
# ============================================================================

import threading
from typing import Any
from typing import Optional
from typing import Tuple

from di_effect_compat.cachetools import TTLCache
from di_effect_core.exceptions.contract import ContractError

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'GlobalCache',
    'get_global_cache',
    'clear_global_cache',
    'is_missing',
]

# ============================================================================
# Types and Constants
# ============================================================================

_MISSING = object()

# ============================================================================
# Public API
# ============================================================================


class GlobalCache:
    """Process-local TTL cache with explicit lifecycle."""

    def __init__(self, maxsize: int, ttl_s: int) -> None:
        """Initialize the cache with size and TTL limits.

        Args:
            maxsize (int): Maximum number of cache entries.
            ttl_s (int): Time-to-live in seconds for each entry.

        Raises:
            ValueError: If maxsize or ttl_s is not positive.
        """
        if maxsize <= 0:
            raise ValueError('GlobalCache maxsize must be positive')
        if ttl_s <= 0:
            raise ValueError('GlobalCache ttl must be positive')
        self._cache = TTLCache(maxsize=maxsize, ttl=ttl_s)
        self._lock = threading.Lock()

    def get(self, key: Any) -> Any:
        """Get a cached value or the missing sentinel.

        Args:
            key (Any): Cache key to lookup.

        Returns:
            Any: Cached value or missing sentinel.
        """
        with self._lock:
            return self._cache.get(key, _MISSING)

    def set(self, key: Any, value: Any) -> None:
        """Store a value in the cache.

        Args:
            key (Any): Cache key to set.
            value (Any): Value to store.
        """
        with self._lock:
            self._cache[key] = value

    def clear(self) -> None:
        """Clear all cache entries.

        Notes:
            Resets the cache contents in-place.
        """
        with self._lock:
            self._cache.clear()


def get_global_cache(maxsize: int, ttl_s: int) -> GlobalCache:
    """Return the process-global cache instance.

    Args:
        maxsize (int): Maximum number of cache entries.
        ttl_s (int): Time-to-live in seconds for each entry.

    Returns:
        GlobalCache: Process-global cache singleton.

    Raises:
        ContractError: If the cache already exists with different settings.

    Notes:
        Lazily initializes the cache on first access.
    """
    config = (maxsize, ttl_s)
    with _GLOBAL_LOCK:
        cache = _GLOBAL_STATE.cache
        if cache is None:
            cache = GlobalCache(maxsize=maxsize, ttl_s=ttl_s)
            _GLOBAL_STATE.cache = cache
            _GLOBAL_STATE.config = config
            return cache
        if config != _GLOBAL_STATE.config:
            raise ContractError('GlobalCache already initialized with different config')
        return cache


def clear_global_cache() -> None:
    """Clear and reset the global cache.

    Notes:
        Resets the singleton so new settings can be applied.
    """
    with _GLOBAL_LOCK:
        if _GLOBAL_STATE.cache is not None:
            _GLOBAL_STATE.cache.clear()
        _GLOBAL_STATE.cache = None
        _GLOBAL_STATE.config = None


def is_missing(value: Any) -> bool:
    """Return True if the value matches the cache missing sentinel.

    Args:
        value (Any): Value to check.

    Returns:
        bool: ``True`` when value is the internal missing sentinel.
    """
    return value is _MISSING


# ============================================================================
# Private Helpers
# ============================================================================


class _GlobalCacheState:
    __slots__ = ('cache', 'config')

    def __init__(self) -> None:
        self.cache: Optional[GlobalCache] = None
        self.config: Optional[Tuple[int, int]] = None


# ============================================================================
# Module State
# ============================================================================

_GLOBAL_STATE = _GlobalCacheState()
_GLOBAL_LOCK = threading.Lock()
