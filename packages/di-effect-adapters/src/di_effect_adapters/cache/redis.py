"""Redis adapter helpers.

Responsibility: Provide Redis client, snapshot, and cache helpers for adapter surfaces.
Usage: Use when bridging Redis-compatible services into di-effect.
Boundary: No orchestration or non-Redis provider logic.
"""

# ============================================================================
# Imports
# ============================================================================

import pickle  # nosec B403
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple

from cachetools import LRUCache

from di_effect_adapters.cache.redis_settings import resolve_redis_settings
from di_effect_adapters.integrations.dependencies import adapter_optional_dependency
from di_effect_adapters.integrations.registry import DEPENDENCY_REDIS
from di_effect_adapters.integrations.registry import DEPENDENCY_REDIS_ASYNCIO
from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.normalize.tokens.numbers import int_token
from di_effect_core.optional.core import optional_available
from di_effect_core.optional.core import require_callable
from di_effect_core.runtime.cache import AsyncCacheBase

# ============================================================================
# Types and Constants
# ============================================================================

_REDIS = adapter_optional_dependency(DEPENDENCY_REDIS)
_AIREDIS = adapter_optional_dependency(DEPENDENCY_REDIS_ASYNCIO)
_CURSOR_PAIR_LEN = 2

# ============================================================================
# Public API
# ============================================================================


def create_redis_client(
    *,
    url: Optional[str] = None,
    host: Optional[str] = None,
    port: Optional[int] = None,
    db: Optional[int] = None,
    module: Optional[DynamicValue] = None,
    **kwargs: object,
) -> object:
    """Create a Redis client using redis-py."""
    driver = module or _REDIS.require('adapters.redis')

    if url:
        normalized_url = normalize_non_empty_str(url, field='url')
        from_url = getattr(driver, 'from_url', None)
        if callable(from_url):
            return from_url(normalized_url, **kwargs)

    settings = resolve_redis_settings(host=host, port=port, db=db)
    client_class = getattr(driver, 'Redis', None)
    client_class = require_callable(client_class, message='redis Redis class not found')
    options = dict(kwargs)
    options['host'] = settings.host
    options['port'] = settings.port
    options['db'] = settings.db
    return client_class(**options)


def read_redis_snapshot(
    *,
    client: Optional[DynamicValue] = None,
    url: Optional[str] = None,
    host: Optional[str] = None,
    port: Optional[int] = None,
    db: Optional[int] = None,
    match: Optional[str] = None,
    count: int = 1000,
    decode: bool = True,
    include_types: Optional[Sequence[str]] = None,
    **kwargs: object,
) -> Mapping[str, object]:
    """Read a Redis key snapshot using SCAN."""
    if client is None:
        client = create_redis_client(
            url=url,
            host=host,
            port=port,
            db=db,
            **kwargs,
        )
    if count <= 0:
        raise ValueError('count must be positive')
    return _snapshot_from_client(
        client,
        match=match,
        count=count,
        decode=decode,
        include_types=include_types,
    )


class RedisCache(AsyncCacheBase):
    """Redis-based distributed cache."""

    cache_feature = 'adapters.redis_cache'

    def __init__(
        self,
        host: Optional[str] = None,
        port: Optional[int] = None,
        db: Optional[int] = None,
        **kwargs: object,
    ) -> None:
        """Initialize Redis cache."""
        redis = _AIREDIS.require('adapters.redis_cache')
        settings = resolve_redis_settings(host=host, port=port, db=db)
        self.redis: DynamicValue = redis.Redis(
            host=settings.host, port=settings.port, db=settings.db, **kwargs
        )

    async def get(self, key: str) -> Optional[object]:
        """Get value from cache."""
        value = await self.redis.get(key)
        if value is None:
            return None
        return pickle.loads(value)  # nosec B301  # noqa: S301

    async def set(self, key: str, value: object, ttl: Optional[int] = None) -> None:
        """Set value in cache."""
        serialized = pickle.dumps(value)  # nosec B301
        if ttl:
            await self.redis.setex(key, ttl, serialized)
        else:
            await self.redis.set(key, serialized)

    async def delete(self, key: str) -> None:
        """Delete key from cache."""
        await self.redis.delete(key)

    async def clear(self) -> None:
        """Clear all keys in the current database."""
        await self.redis.flushdb()


class HybridCache(AsyncCacheBase):
    """Two-tier cache: L1 (memory) + optional L2 (Redis)."""

    cache_feature = 'adapters.hybrid_cache'

    def __init__(
        self,
        l1_maxsize: int = 128,
        l2_host: Optional[str] = None,
        l2_port: Optional[int] = None,
        l2_db: Optional[int] = None,
        **l2_kwargs: object,
    ) -> None:
        """Initialize hybrid cache."""
        self.l1_cache = LRUCache(maxsize=l1_maxsize)
        self.l2_cache = None
        if optional_available(_AIREDIS):
            self.l2_cache = RedisCache(host=l2_host, port=l2_port, db=l2_db, **l2_kwargs)

    async def get(self, key: str) -> Optional[object]:
        """Get a value from cache."""
        if key in self.l1_cache:
            return self.l1_cache[key]
        if self.l2_cache is not None:
            value = await self.l2_cache.get(key)
            if value is not None:
                self.l1_cache[key] = value
                return value
        return None

    async def set(self, key: str, value: object, ttl: Optional[int] = None) -> None:
        """Set value in both L1 and L2."""
        self.l1_cache[key] = value
        if self.l2_cache is not None:
            await self.l2_cache.set(key, value, ttl)

    async def delete(self, key: str) -> None:
        """Delete a key from both L1 and L2."""
        if key in self.l1_cache:
            del self.l1_cache[key]
        if self.l2_cache is not None:
            await self.l2_cache.delete(key)

    async def clear(self) -> None:
        """Clear both L1 and L2 caches."""
        self.l1_cache.clear()
        if self.l2_cache is not None:
            await self.l2_cache.clear()


# ============================================================================
# Private Helpers
# ============================================================================


def _decode_value(value: object) -> object:
    if isinstance(value, bytes):
        return value.decode('utf-8')
    if isinstance(value, Mapping):
        return {_decode_value(key): _decode_value(item) for key, item in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [_decode_value(item) for item in value]
    return value


def _resolve_cursor(value: object) -> Tuple[int, Sequence[object]]:
    if isinstance(value, (list, tuple)) and len(value) == _CURSOR_PAIR_LEN:
        cursor, batch = value
        if isinstance(batch, (list, tuple, set)):
            return int_token(cursor), list(batch)
    raise ValueError('redis scan must return (cursor, keys)')


def _snapshot_from_client(  # noqa: C901
    client: DynamicValue,
    *,
    match: Optional[str],
    count: int,
    decode: bool,
    include_types: Optional[Sequence[str]],
) -> Mapping[str, object]:
    cursor = 0
    snapshot = {}
    while True:
        cursor, keys = _resolve_cursor(client.scan(cursor=cursor, match=match, count=count))
        for key in keys:
            raw_key = _decode_value(key) if decode else key
            key_type = client.type(key)
            key_type = _decode_value(key_type) if decode else key_type
            key_type_str = str(key_type)
            if include_types and key_type_str not in include_types:
                continue
            if key_type_str == 'string':
                value = client.get(key)
            elif key_type_str == 'hash':
                value = client.hgetall(key)
            elif key_type_str == 'list':
                value = client.lrange(key, 0, -1)
            elif key_type_str == 'set':
                value = client.smembers(key)
            elif key_type_str == 'zset':
                value = client.zrange(key, 0, -1, withscores=True)
            else:
                value = client.get(key)
            if decode:
                value = _decode_value(value)
            snapshot[str(raw_key)] = {
                'type': key_type_str,
                'value': value,
            }
        if cursor == 0:
            break
    return snapshot
