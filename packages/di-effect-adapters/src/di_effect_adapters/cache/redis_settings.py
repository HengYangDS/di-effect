"""Redis connection setting helpers.

Responsibility: Resolve Redis connection settings from overrides and environment.
Usage: Import from Redis client/cache helpers and focused tests.
Boundary: Settings resolution only; client creation and data access live in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from typing import Optional

from di_effect_compat.runtime.attrs import frozen
from di_effect_core.normalize.strings import normalize_non_empty_str

# ============================================================================
# Types and Constants
# ============================================================================

_DEFAULT_HOST_ENV = 'DI_EFFECT_DEFAULT_HOST'

# ============================================================================
# Types and Constants
# ============================================================================

_DEFAULT_HOST_ENV = 'DI_EFFECT_DEFAULT_HOST'

# ============================================================================
# Public API
# ============================================================================


@frozen
class RedisSettings:
    """Redis connection settings."""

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
    """Resolve Redis settings from overrides and environment variables."""
    env_host = os.getenv(f'{env_prefix}HOST')
    env_port = _env_int(f'{env_prefix}PORT')
    env_db = _env_int(f'{env_prefix}DB')
    host_value = (
        normalize_non_empty_str(host or env_host, field='host') if (host or env_host) else None
    )
    if host_value is None:
        host_value = os.getenv(_DEFAULT_HOST_ENV, 'localhost')
    port_value = port if port is not None else env_port if env_port is not None else 6379
    db_value = db if db is not None else env_db if env_db is not None else 0
    if not isinstance(port_value, int) or port_value <= 0:
        raise ValueError('port must be a positive integer')
    if not isinstance(db_value, int) or db_value < 0:
        raise ValueError('db must be a non-negative integer')
    return RedisSettings(host=host_value, port=port_value, db=db_value)


# ============================================================================
# Private Helpers
# ============================================================================


def _env_int(key: str) -> Optional[int]:
    raw = os.getenv(key)
    if raw is None or raw == '':
        return None
    try:
        return int(raw)
    except (TypeError, ValueError) as exc:
        message = f'{key} must be an integer'
        raise ValueError(message) from exc
