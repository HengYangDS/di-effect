"""Redis adapter helpers for di-effect."""

from typing import Any
from typing import Optional

from di_effect_core.normalize import normalize_non_empty_str
from di_effect_core.optional import optional

__all__ = [
    'create_redis_client',
]

REDIS = optional('redis')


def create_redis_client(
    *,
    url: Optional[str] = None,
    host: Optional[str] = None,
    port: Optional[int] = None,
    db: Optional[int] = None,
    module: Optional[object] = None,
    **kwargs: Any,
) -> Any:
    """Create a Redis client using redis-py."""
    driver = module or REDIS.require('redis')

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
    if not callable(client_class):
        raise AttributeError('redis Redis class not found')
    options = dict(kwargs)
    if host_value:
        options['host'] = host_value
    if port is not None:
        options['port'] = port
    if db is not None:
        options['db'] = db
    return client_class(**options)
