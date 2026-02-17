"""In-memory caching strategies (LRU, LFU, TTL).

Features:
    - Multiple eviction strategies
    - Effect-aware caching (cache Right, not Left)
    - Thread-safe and async-safe
    - Cache invalidation support

Example:
    >>> @cached(maxsize=128, strategy='lru')
    ... @fx.effect
    ... async def fetch_user(user_id: int, *, db):
    ...     return await db.query('SELECT * FROM users WHERE id = ?', user_id)
"""

# ============================================================================
# Imports
# ============================================================================

import asyncio
import sys
import threading
import weakref
from typing import Any
from typing import Callable
from typing import Optional

from cachetools import LFUCache
from cachetools import LRUCache
from cachetools import TTLCache

from di_effect_core.wrapping import wraps_async_or_sync
from di_effect_perf.async_utils import get_loop_resource
from di_effect_perf.caching.kernel import _MISSING
from di_effect_perf.caching.kernel import build_async_cached_wrapper
from di_effect_perf.caching.kernel import build_sync_cached_wrapper
from di_effect_perf.caching.kernel import resolve_key_func

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'cached',
    'memoize',
    'CacheInvalidator',
]

# ============================================================================
# Public API
# ============================================================================


# Cache decorators


def cached(
    maxsize: int = 128,
    strategy: str = 'lru',
    ttl: Optional[float] = None,
    key_func: Optional[Callable] = None,
    cache_errors: bool = False,
) -> Callable:
    """Cache decorator for effects.

    By default, only caches successful results (Right values).
    Failed results (Left values) are not cached unless cache_errors=True.

    Args:
        maxsize: Maximum cache size
        strategy: 'lru', 'lfu', or 'ttl'
        ttl: Time to live in seconds (for TTL strategy)
        key_func: Custom key generation function
        cache_errors: Whether to cache error results

    Returns:
        Decorator function

    Example:
        @cached(maxsize=256, strategy='ttl', ttl=600)
        @fx.effect
        async def fetch_user(user_id: int, *, db):
            return await db.query("SELECT * FROM users WHERE id = ?", user_id)
    """
    cache = _build_cache(strategy, maxsize, ttl)

    def decorator(func: Callable) -> Callable:
        key_generator = resolve_key_func(key_func)

        def _cache_info() -> dict:
            return {
                'size': len(cache),
                'maxsize': maxsize,
                'strategy': strategy,
            }

        async_locks = weakref.WeakKeyDictionary()
        async_locks_lock = threading.Lock()

        def _get_async_lock() -> asyncio.Lock:
            return get_loop_resource(
                async_locks,
                async_locks_lock,
                asyncio.Lock,
            )

        async def _get_async(cache_key: str) -> Any:
            lock = _get_async_lock()
            async with lock:
                return cache.get(cache_key, _MISSING)

        async def _set_async(cache_key: str, value: Any) -> None:
            lock = _get_async_lock()
            async with lock:
                cache[cache_key] = value

        def _get_sync(cache_key: str) -> Any:
            return cache.get(cache_key, _MISSING)

        def _set_sync(cache_key: str, value: Any) -> None:
            cache[cache_key] = value

        async_handler = build_async_cached_wrapper(
            func,
            key_generator,
            _get_async,
            _set_async,
            cache_errors,
            feature=None,
        )

        sync_handler = build_sync_cached_wrapper(
            func,
            key_generator,
            _get_sync,
            _set_sync,
            cache_errors,
            feature=None,
        )

        wrapper = wraps_async_or_sync(
            func,
            async_handler=async_handler,
            sync_handler=sync_handler,
            feature='perf.cached',
        )

        # Add cache control methods
        wrapper.cache = cache
        wrapper.cache_clear = cache.clear
        wrapper.cache_info = _cache_info

        return wrapper

    return decorator


# Memoization (simpler alternative)


def memoize(func: Callable) -> Callable:
    """Simple memoization decorator (unbounded cache).

    Args:
        func: Function to memoize

    Returns:
        Memoized function

    Example:
        @memoize
        def expensive_computation(n):
            return sum(range(n))
    """
    return cached(maxsize=sys.maxsize, strategy='lru')(func)


# Cache invalidation


class CacheInvalidator:
    """Helper for cache invalidation patterns.

    Example:
        invalidator = CacheInvalidator()

        @invalidator.register('user')
        @cached(maxsize=128)
        @fx.effect
        async def fetch_user(user_id: int, *, db):
            return await db.query("SELECT * FROM users WHERE id = ?", user_id)

        # Invalidate all 'user' caches
        invalidator.invalidate('user')
    """

    def __init__(self):
        """Initialize invalidator."""
        self.caches = {}

    def register(self, namespace: str) -> Callable:
        """Register cached function in namespace.

        Args:
            namespace: Cache namespace

        Returns:
            Decorator
        """

        def decorator(func: Callable) -> Callable:
            if namespace not in self.caches:
                self.caches[namespace] = []

            # Check if function has cache
            if hasattr(func, 'cache'):
                self.caches[namespace].append(func)

            return func

        return decorator

    def invalidate(self, namespace: str) -> None:
        """Invalidate all caches in namespace.

        Args:
            namespace: Namespace to invalidate
        """
        if namespace in self.caches:
            for func in self.caches[namespace]:
                if hasattr(func, 'cache_clear'):
                    func.cache_clear()

    def invalidate_all(self) -> None:
        """Invalidate all registered caches."""
        for namespace in self.caches:
            self.invalidate(namespace)


# ============================================================================
# Private Helpers
# ============================================================================


def _build_cache(strategy: str, maxsize: int, ttl: Optional[float]) -> Any:
    """Create a cache instance for the selected strategy."""
    if strategy == 'lru':
        return LRUCache(maxsize=maxsize)
    if strategy == 'lfu':
        return LFUCache(maxsize=maxsize)
    if strategy == 'ttl':
        return TTLCache(maxsize=maxsize, ttl=300.0 if ttl is None else ttl)
    raise ValueError(f'Unknown cache strategy: {strategy}')
