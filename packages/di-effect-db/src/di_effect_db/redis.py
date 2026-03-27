"""Redis adapter helpers for di-effect.

Responsibility: Adapt redis adapter helpers for di-effect.
Usage: Use to bridge external systems into di-effect.
Boundary: No orchestration or lifecycle management beyond the adapter surface.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.optional.core import optional
from di_effect_core.optional.core import require_callable

# ============================================================================
# Dependency Guard
# ============================================================================

_REDIS = optional('redis')

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'create_redis_client',
    'read_redis_snapshot',
]

# ============================================================================
# Types and Constants
# ============================================================================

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
    module: Optional[object] = None,
    **kwargs: Any,
) -> Any:
    """Create a Redis client using redis-py.

    Args:
        url (Optional[str]): Input url.
        host (Optional[str]): Input host.
        port (Optional[int]): Input port.
        db (Optional[int]): Input db.
        module (Optional[object]): Input module.
        **kwargs (Any): Keyword arguments.

    Returns:
        Any: Computed result.

    Raises:
        ValueError: Raised when the operation fails.
    """
    driver = module or _REDIS.require('redis')

    if url:
        url = normalize_non_empty_str(url, field='url')
        from_url = getattr(driver, 'from_url', None)
        if callable(from_url):
            return from_url(url, **kwargs)

    host_value = normalize_non_empty_str(host, field='host') if host else None
    if port is not None and (not isinstance(port, int) or port <= 0):
        raise ValueError('port must be a positive integer')
    if db is not None and (not isinstance(db, int) or db < 0):
        raise ValueError('db must be a non-negative integer')

    client_class = getattr(driver, 'Redis', None)
    client_class = require_callable(client_class, message='redis Redis class not found')
    options = dict(kwargs)
    if host_value:
        options['host'] = host_value
    if port is not None:
        options['port'] = port
    if db is not None:
        options['db'] = db
    return client_class(**options)


def read_redis_snapshot(
    *,
    client: Optional[Any] = None,
    url: Optional[str] = None,
    host: Optional[str] = None,
    port: Optional[int] = None,
    db: Optional[int] = None,
    match: Optional[str] = None,
    count: int = 1000,
    decode: bool = True,
    include_types: Optional[Sequence[str]] = None,
    **kwargs: Any,
) -> Mapping[str, object]:
    """Read a Redis key snapshot using SCAN.

    Args:
        client (Optional[Any]): Input client.
        url (Optional[str]): Input url.
        host (Optional[str]): Input host.
        port (Optional[int]): Input port.
        db (Optional[int]): Input db.
        match (Optional[str]): Input match.
        count (int): Input count.
        decode (bool): Input decode.
        include_types (Optional[Sequence[str]]): Input include types.
        **kwargs (Any): Keyword arguments.

    Returns:
        Mapping[str, object]: Computed result.

    Raises:
        ValueError: Raised when the operation fails.
    """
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


# ============================================================================
# Private Helpers
# ============================================================================


def _decode_value(value: Any) -> Any:
    """Decode value.

    Args:
        value (Any): Input value.

    Returns:
        Any: Computed result.
    """
    if isinstance(value, bytes):
        return value.decode('utf-8')
    if isinstance(value, Mapping):
        return {_decode_value(key): _decode_value(item) for key, item in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [_decode_value(item) for item in value]
    return value


def _resolve_cursor(value: Any) -> Tuple[int, Any]:
    """Resolve cursor.

    Args:
        value (Any): Input value.

    Returns:
        Tuple[int, Any]: Computed result.

    Raises:
        ValueError: Raised when the operation fails.
    """
    if isinstance(value, (list, tuple)) and len(value) == _CURSOR_PAIR_LEN:
        cursor, batch = value
        try:
            return int(cursor), batch
        except (TypeError, ValueError):
            return 0, batch
    raise ValueError('redis scan must return (cursor, keys)')


def _snapshot_from_client(  # noqa: C901
    client: Any,
    *,
    match: Optional[str],
    count: int,
    decode: bool,
    include_types: Optional[Sequence[str]],
) -> Mapping[str, object]:
    """Return snapshot from client.

    Args:
        client (Any): Input client.
        match (Optional[str]): Input match.
        count (int): Input count.
        decode (bool): Input decode.
        include_types (Optional[Sequence[str]]): Input include types.

    Returns:
        Mapping[str, object]: Computed result.
    """
    cursor = 0
    snapshot: dict = {}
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
