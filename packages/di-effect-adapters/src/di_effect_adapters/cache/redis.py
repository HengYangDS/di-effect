"""Redis adapter helpers.

Responsibility: Provide Redis client, snapshot, and cache helpers for adapter surfaces.
Usage: Use when bridging Redis-compatible services into di-effect.
Boundary: No orchestration or non-Redis provider logic.
"""

# ============================================================================
# Imports
# ============================================================================

import json
import time
from collections.abc import Mapping
from collections.abc import Sequence

from cachetools import LRUCache

from di_effect_adapters.cache.redis_settings import resolve_redis_settings
from di_effect_adapters.integrations.dependencies import adapter_optional_dependency
from di_effect_adapters.integrations.registry import DEPENDENCY_REDIS
from di_effect_adapters.integrations.registry import DEPENDENCY_REDIS_ASYNCIO
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.normalize.tokens.numbers import int_token
from di_effect_core.optional.core import optional_available
from di_effect_core.optional.core import require_callable
from di_effect_core.runtime.cache import AsyncCacheBase
from di_effect_core.typing.dynamic import DynamicValue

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
    url: str | None = None,
    host: str | None = None,
    port: int | None = None,
    db: int | None = None,
    module: DynamicValue | None = None,
    **kwargs: object,
) -> object:
    """Create a Redis client using redis-py."""
    driver = module if module is not None else _REDIS.require("adapters.redis")

    if url:
        normalized_url = normalize_non_empty_str(url, field="url")
        from_url = getattr(driver, "from_url", None)
        if callable(from_url):
            return from_url(normalized_url, **kwargs)

    settings = resolve_redis_settings(host=host, port=port, db=db)
    client_class = getattr(driver, "Redis", None)
    client_class = require_callable(client_class, message="redis Redis class not found")
    options = dict(kwargs)
    options["host"] = settings.host
    options["port"] = settings.port
    options["db"] = settings.db
    return client_class(**options)


def read_redis_snapshot(
    *,
    client: DynamicValue | None = None,
    url: str | None = None,
    host: str | None = None,
    port: int | None = None,
    db: int | None = None,
    match: str | None = None,
    count: int = 1000,
    decode: bool = True,
    include_types: Sequence[str] | None = None,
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
        raise ValueError("count must be positive")
    return _snapshot_from_client(
        client,
        match=match,
        count=count,
        decode=decode,
        include_types=include_types,
    )


class RedisCache(AsyncCacheBase):
    """Redis-based distributed cache."""

    cache_feature = "adapters.redis_cache"

    def __init__(
        self,
        host: str | None = None,
        port: int | None = None,
        db: int | None = None,
        **kwargs: object,
    ) -> None:
        """Initialize Redis cache."""
        redis = _AIREDIS.require("adapters.redis_cache")
        settings = resolve_redis_settings(host=host, port=port, db=db)
        self.redis: DynamicValue = redis.Redis(
            host=settings.host, port=settings.port, db=settings.db, **kwargs
        )
        self._prefix = "di-effect:"

    def _key(self, key: str) -> str:
        """Return the Redis key of one cache entry under this cache's prefix."""
        return f"{self._prefix}{key}"

    async def get(self, key: str) -> object | None:
        """Get a JSON value from cache."""
        value = await self.redis.get(self._key(key))
        if value is None:
            return None
        if isinstance(value, bytes):
            value = value.decode("utf-8")
        return json.loads(value)

    async def set(self, key: str, value: object, ttl: int | None = None) -> None:
        """Set a JSON-serializable value in cache."""
        serialized = json.dumps(value)
        if ttl:
            await self.redis.setex(self._key(key), ttl, serialized)
        else:
            await self.redis.set(self._key(key), serialized)

    async def ttl(self, key: str) -> int | None:
        """Return remaining lifetime in seconds, 0 when gone, None when no expiry."""
        remaining = await self.redis.ttl(self._key(key))
        if remaining is None:
            return 0
        remaining_int = int(remaining)
        if remaining_int == -1:
            return None
        return max(remaining_int, 0)

    async def delete(self, key: str) -> None:
        """Delete key from cache."""
        await self.redis.delete(self._key(key))

    async def clear(self) -> None:
        """Delete this cache's keys without touching other users of the database."""
        keys = [key async for key in self.redis.scan_iter(match=f"{self._prefix}*")]
        if keys:
            await self.redis.delete(*keys)


class HybridCache(AsyncCacheBase):
    """Two-tier cache: L1 (memory) + optional L2 (Redis)."""

    cache_feature = "adapters.hybrid_cache"

    def __init__(
        self,
        l1_maxsize: int = 128,
        l2_host: str | None = None,
        l2_port: int | None = None,
        l2_db: int | None = None,
        **l2_kwargs: object,
    ) -> None:
        """Initialize hybrid cache."""
        self.l1_cache = LRUCache(maxsize=l1_maxsize)
        self.l2_cache = None
        if optional_available(_AIREDIS):
            self.l2_cache = RedisCache(host=l2_host, port=l2_port, db=l2_db, **l2_kwargs)

    async def get(self, key: str) -> object | None:
        """Get a value from cache."""
        cached_entry = self.l1_cache.get(key)
        if cached_entry is not None:
            value, deadline = cached_entry
            if deadline is None or time.monotonic() < deadline:
                return value
            del self.l1_cache[key]
        if self.l2_cache is not None:
            value = await self.l2_cache.get(key)
            if value is not None:
                remaining = await self.l2_cache.ttl(key)
                deadline = None if remaining is None else time.monotonic() + remaining
                self.l1_cache[key] = (value, deadline)
                return value
        return None

    async def set(self, key: str, value: object, ttl: int | None = None) -> None:
        """Set a value in both L1 and L2."""
        deadline = time.monotonic() + ttl if ttl else None
        self.l1_cache[key] = (value, deadline)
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
        return value.decode("utf-8")
    if isinstance(value, Mapping):
        return {_decode_value(key): _decode_value(item) for key, item in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [_decode_value(item) for item in value]
    return value


def _resolve_cursor(value: object) -> tuple[int, Sequence[object]]:
    if isinstance(value, (list, tuple)) and len(value) == _CURSOR_PAIR_LEN:
        cursor, batch = value
        if isinstance(batch, (list, tuple, set)):
            return int_token(cursor), list(batch)
    raise ValueError("redis scan must return (cursor, keys)")


def _snapshot_from_client(  # noqa: C901
    client: DynamicValue,
    *,
    match: str | None,
    count: int,
    decode: bool,
    include_types: Sequence[str] | None,
) -> Mapping[str, object]:
    cursor = 0
    snapshot = {}
    while True:
        cursor, keys = _resolve_cursor(client.scan(cursor=cursor, match=match, count=count))
        for key in keys:
            raw_key = _decode_value(key) if decode else key
            key_type = _decode_value(client.type(key))
            key_type_str = str(key_type)
            if include_types and key_type_str not in include_types:
                continue
            if key_type_str == "string":
                value = client.get(key)
            elif key_type_str == "hash":
                value = client.hgetall(key)
            elif key_type_str == "list":
                value = client.lrange(key, 0, -1)
            elif key_type_str == "set":
                value = client.smembers(key)
            elif key_type_str == "zset":
                value = client.zrange(key, 0, -1, withscores=True)
            else:
                value = client.get(key)
            if decode:
                value = _decode_value(value)
            snapshot[str(raw_key)] = {
                "type": key_type_str,
                "value": value,
            }
        if cursor == 0:
            break
    return snapshot
