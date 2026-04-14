"""Redis-based distributed caching.

Responsibility: Implement Redis-backed cache adapter.
Usage: Use for distributed cache when Redis protocol is available.
Boundary: No in-memory caching or persistence beyond Redis.
"""

# ============================================================================
# Imports
# ============================================================================

# Cache uses trusted in-process payloads.
import pickle  # nosec B403
from typing import Any
from typing import Optional

from di_effect_core.optional.core import optional
from di_effect_core.runtime.caching.base import AsyncCacheBase
from di_effect_core.runtime.caching.config import resolve_redis_settings

# ============================================================================
# Dependency Guard
# ============================================================================

_AIREDIS = optional('redis', import_path='redis.asyncio')

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'RedisCache',
]

# ============================================================================
# Public API
# ============================================================================


class RedisCache(AsyncCacheBase):
    """Redis-based distributed cache.

    Attributes:
        cache_feature (str): Feature label used for cache instrumentation.

    Example:
        >>> cache = RedisCache()
        >>> # configure via DI_EFFECT_REDIS_HOST / DI_EFFECT_REDIS_PORT or pass host/port
        >>> @cache.cached(ttl=300)
        ... async def fetch_data():
        ...     return expensive_computation()
    """

    cache_feature: str = 'perf.cached_redis'

    def __init__(
        self,
        host: Optional[str] = None,
        port: Optional[int] = None,
        db: Optional[int] = None,
        **kwargs: Any,
    ):
        """Initialize Redis cache.

        Args:
            host (Optional[str]): Redis host.
            port (Optional[int]): Redis port.
            db (Optional[int]): Redis database number.
            **kwargs (Any): Additional Redis connection parameters.
        """
        redis = _AIREDIS.require('RedisCache')
        settings = resolve_redis_settings(host=host, port=port, db=db)
        self.redis = redis.Redis(host=settings.host, port=settings.port, db=settings.db, **kwargs)

    async def get(self, key: str) -> Optional[Any]:
        """Get value from cache.

        Args:
            key (str): Cache key.

        Returns:
            Optional[Any]: Cached value or `None`.
        """
        value = await self.redis.get(key)
        if value is None:
            return None
        return pickle.loads(value)  # nosec B301  # noqa: S301

    async def set(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        """Set value in cache.

        Args:
            key (str): Cache key.
            value (Any): Value to cache.
            ttl (Optional[int]): Time to live in seconds.
        """
        serialized = pickle.dumps(value)  # nosec B301
        if ttl:
            await self.redis.setex(key, ttl, serialized)
        else:
            await self.redis.set(key, serialized)

    async def delete(self, key: str) -> None:
        """Delete key from cache.

        Args:
            key (str): Cache key.
        """
        await self.redis.delete(key)

    async def clear(self) -> None:
        """Clear all keys in current database."""
        await self.redis.flushdb()
