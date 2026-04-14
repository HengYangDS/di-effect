"""Hybrid caching (L1 memory + L2 Redis).

Responsibility: Implement two-tier cache behavior across memory and Redis.
Usage: Use when you need local and distributed cache layers.
Boundary: No Redis client configuration beyond cache interface.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Optional

from di_effect_compat.cachetools import LRUCache
from di_effect_core.optional.core import optional_available
from di_effect_core.runtime.caching.base import AsyncCacheBase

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


class HybridCache(AsyncCacheBase):
    """Two-tier cache: L1 (memory) + L2 (Redis).

    Provides process-local fast access with distributed fallback.

    Attributes:
        cache_feature (str): Feature label used for cache instrumentation.

    Example:
        >>> cache = HybridCache(l1_maxsize=128)
        >>> # configure via DI_EFFECT_REDIS_HOST / DI_EFFECT_REDIS_PORT or pass l2_host
        >>> @cache.cached(ttl=300)
        ... async def expensive_query():
        ...     return result
    """

    def __init__(
        self,
        l1_maxsize: int = 128,
        l2_host: Optional[str] = None,
        l2_port: Optional[int] = None,
        l2_db: Optional[int] = None,
        **l2_kwargs: Any,
    ):
        """Initialize hybrid cache.

        Args:
            l1_maxsize (int): L1 cache max size.
            l2_host (Optional[str]): Redis host.
            l2_port (Optional[int]): Redis port.
            l2_db (Optional[int]): Redis database.
            **l2_kwargs (Any): Additional Redis parameters.
        """
        # L1: In-memory LRU cache
        self.l1_cache = LRUCache(maxsize=l1_maxsize)

        # L2: Redis cache (optional)
        self.l2_cache: Optional[RedisCache] = None
        if optional_available(_AIREDIS):
            self.l2_cache = RedisCache(host=l2_host, port=l2_port, db=l2_db, **l2_kwargs)

    cache_feature: str = 'perf.cached_hybrid'

    async def get(self, key: str) -> Optional[Any]:
        """Get value from cache (L1 then L2).

        Args:
            key (str): Cache key.

        Returns:
            Optional[Any]: Cached value or `None`.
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
            key (str): Cache key.
            value (Any): Value to cache.
            ttl (Optional[int]): Time to live in seconds for the L2 cache.
        """
        # Set in L1
        self.l1_cache[key] = value

        # Set in L2
        if self.l2_cache:
            await self.l2_cache.set(key, value, ttl)

    async def delete(self, key: str) -> None:
        """Delete key from both L1 and L2.

        Args:
            key (str): Cache key.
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
