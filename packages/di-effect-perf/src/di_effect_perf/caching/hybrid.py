"""Hybrid caching (L1 memory + L2 Redis).

Two-tier caching for optimal performance:
- L1: Fast in-memory cache (process-local)
- L2: Distributed Redis cache (shared across processes)

Note: L2 targets the Redis protocol; Redis-compatible engines (for example,
Dragonfly) are usable when you stay within core commands.

Example:
    >>> from di_effect_perf.caching.hybrid import HybridCache
    >>> cache = HybridCache(l1_maxsize=128, l2_host='localhost')
    >>> @cache.cached(ttl=300)
    ... async def fetch_data():
    ...     return expensive_computation()
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Optional

from cachetools import LRUCache

from di_effect_core.optional import optional_available
from di_effect_perf.caching.base import AsyncCacheBase

from .redis import _AIREDIS
from .redis import RedisCache

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'HybridCache',
]

# ============================================================================
# Public API
# ============================================================================


# Hybrid cache


class HybridCache(AsyncCacheBase):
    """Two-tier cache: L1 (memory) + L2 (Redis).

    Provides process-local fast access with distributed fallback.

    Example:
        >>> cache = HybridCache(l1_maxsize=128, l2_host='localhost')
        >>> @cache.cached(ttl=300)
        ... async def expensive_query():
        ...     return result
    """

    def __init__(
        self,
        l1_maxsize: int = 128,
        l2_host: str = 'localhost',
        l2_port: int = 6379,
        l2_db: int = 0,
        **l2_kwargs,
    ):
        """Initialize hybrid cache.

        Args:
            l1_maxsize: L1 cache max size
            l2_host: Redis host
            l2_port: Redis port
            l2_db: Redis database
            **l2_kwargs: Additional Redis parameters
        """
        # L1: In-memory LRU cache
        self.l1_cache = LRUCache(maxsize=l1_maxsize)

        # L2: Redis cache (optional)
        self.l2_cache: Optional[RedisCache] = None
        if optional_available(_AIREDIS):
            self.l2_cache = RedisCache(host=l2_host, port=l2_port, db=l2_db, **l2_kwargs)

    cache_feature = 'perf.cached_hybrid'

    async def get(self, key: str) -> Optional[Any]:
        """Get value from cache (L1 then L2).

        Args:
            key: Cache key

        Returns:
            Cached value or None
        """
        # Check L1
        if key in self.l1_cache:
            return self.l1_cache[key]

        # Check L2
        if self.l2_cache:
            value = await self.l2_cache.get(key)
            if value is not None:
                # Populate L1
                self.l1_cache[key] = value
                return value

        return None

    async def set(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        """Set value in both L1 and L2.

        Args:
            key: Cache key
            value: Value to cache
            ttl: Time to live in seconds (L2 only)
        """
        # Set in L1
        self.l1_cache[key] = value

        # Set in L2
        if self.l2_cache:
            await self.l2_cache.set(key, value, ttl)

    async def delete(self, key: str) -> None:
        """Delete key from both L1 and L2.

        Args:
            key: Cache key
        """
        # Delete from L1
        if key in self.l1_cache:
            del self.l1_cache[key]

        # Delete from L2
        if self.l2_cache:
            await self.l2_cache.delete(key)

    async def clear(self) -> None:
        """Clear both L1 and L2."""
        # Clear L1
        self.l1_cache.clear()

        # Clear L2
        if self.l2_cache:
            await self.l2_cache.clear()
