"""Redis cache configuration helpers.

Responsibility: Resolve cache-related environment configuration.
Usage: Use to default Redis connection settings across caches.
Boundary: No IO beyond environment access.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from typing import Optional

from di_effect_compat.attrs import frozen
from di_effect_core.normalize.strings import normalize_optional_str

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'RedisSettings',
    'resolve_redis_settings',
]

# ============================================================================
# Types and Constants
# ============================================================================

_DEFAULT_HOST_ENV = 'DI_EFFECT_DEFAULT_HOST'

# ============================================================================
# Public API
# ============================================================================


@frozen
class RedisSettings:
    """Redis connection settings.

    Attributes:
        host (str): Redis host name.
        port (int): Redis port number.
        db (int): Redis database index.
    """

    host: str
    port: int
    db: int


def resolve_redis_settings(
    *,
    host: Optional[str] = None,
    port: Optional[int] = None,
    db: Optional[int] = None,
    env_prefix: str = 'DI_EFFECT_REDIS_',
) -> RedisSettings:
    """Resolve Redis settings from overrides and environment variables.

    Args:
        host (Optional[str]): Redis host override.
        port (Optional[int]): Redis port override.
        db (Optional[int]): Redis database index override.
        env_prefix (str): Environment variable prefix for defaults.

    Returns:
        RedisSettings: Resolved Redis settings.
    """
    env_host = _get_env(f'{env_prefix}HOST')
    env_port = _env_int(f'{env_prefix}PORT')
    env_db = _env_int(f'{env_prefix}DB')
    host_value = normalize_optional_str(host or env_host, field='host') or _resolve_default_host()
    port_value = port if port is not None else env_port if env_port is not None else 6379
    db_value = db if db is not None else env_db if env_db is not None else 0
    return RedisSettings(host=host_value, port=port_value, db=db_value)


# ============================================================================
# Private Helpers
# ============================================================================


def _env_int(key: str) -> Optional[int]:
    """Parse an environment variable into an integer.

    Args:
        key (str): Environment variable name.

    Returns:
        Optional[int]: Parsed integer or None when unset.

    Raises:
        ValueError: When the environment value cannot be parsed.
    """
    raw = _get_env(key)
    if raw is None or raw == '':
        return None
    try:
        return int(raw)
    except (TypeError, ValueError) as exc:
        raise ValueError(f'{key} must be an integer') from exc


def _get_env(key: str, default: Optional[str] = None) -> Optional[str]:
    """Return one environment variable using case-insensitive lookup.

    Args:
        key (str): Environment variable name.
        default (Optional[str]): Fallback value when unset.

    Returns:
        Optional[str]: Resolved environment value or the provided default.
    """
    if key in os.environ:
        return os.environ[key]
    normalized = key.casefold()
    for env_key, value in os.environ.items():
        if env_key.casefold() == normalized:
            return value
    return default


def _resolve_default_host(default: str = 'localhost') -> str:
    """Resolve the default host for Redis connection helpers.

    Args:
        default (str): Fallback host when the repo default is unset.

    Returns:
        str: Resolved default host.
    """
    return str(_get_env(_DEFAULT_HOST_ENV, default) or default)
