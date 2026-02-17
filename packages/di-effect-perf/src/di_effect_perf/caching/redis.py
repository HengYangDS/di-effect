"""Redis-based distributed caching.

Compatible with Redis-protocol engines (for example, Dragonfly) when used with
core Redis commands.

Requires redis-py package (optional dependency).

Example:
    >>> from di_effect_perf.caching.redis import RedisCache
    >>> cache = RedisCache(host='localhost', port=6379)
    >>> @cache.cached(ttl=300)
    ... @fx.effect
    ... async def fetch_user(user_id: int, *, db):
    ...     return await db.query('SELECT * FROM users WHERE id = ?', user_id)
"""

# ============================================================================
# Imports
# ============================================================================

import pickle
from typing import Any
from typing import Optional

from di_effect_core.optional import optional
from di_effect_perf.caching.base import AsyncCacheBase

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'RedisCache',
]

# ============================================================================
# Types and Constants
# ============================================================================

_AIREDIS = optional('redis', import_path='redis.asyncio')

# ============================================================================
# Public API
# ============================================================================


# Redis cache


class RedisCache(AsyncCacheBase):
    """Redis-based distributed cache.

    Example:
        >>> cache = RedisCache(host='localhost', port=6379)
        >>> @cache.cached(ttl=300)
        ... async def fetch_data():
        ...     return expensive_computation()
    """

    def __init__(self, host: str = 'localhost', port: int = 6379, db: int = 0, **kwargs):
        """Initialize Redis cache.

        Args:
            host: Redis host
            port: Redis port
            db: Redis database number
            **kwargs: Additional redis connection parameters
        """
        redis = _AIREDIS.require('RedisCache')
        self.redis = redis.Redis(host=host, port=port, db=db, **kwargs)

    cache_feature = 'perf.cached_redis'

    async def get(self, key: str) -> Optional[Any]:
        """Get value from cache.

        Args:
            key: Cache key

        Returns:
            Cached value or None
        """
        value = await self.redis.get(key)
        if value is None:
            return None
        return pickle.loads(value)

    async def set(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        """Set value in cache.

        Args:
            key: Cache key
            value: Value to cache
            ttl: Time to live in seconds
        """
        serialized = pickle.dumps(value)
        if ttl:
            await self.redis.setex(key, ttl, serialized)
        else:
            await self.redis.set(key, serialized)

    async def delete(self, key: str) -> None:
        """Delete key from cache.

        Args:
            key: Cache key
        """
        await self.redis.delete(key)

    async def clear(self) -> None:
        """Clear all keys in current database."""
        await self.redis.flushdb()
