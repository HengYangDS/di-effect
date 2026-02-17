"""MySQL adapter helpers for di-effect."""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Optional

from di_effect_core.normalize import normalize_non_empty_str
from di_effect_core.normalize import normalize_optional_str
from di_effect_core.optional import optional
from di_effect_db.sessions import ResourcePool

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'create_mysql_connection',
    'create_mysql_pool',
]

# ============================================================================
# Types and Constants
# ============================================================================

_MYSQL = optional('pymysql')

# ============================================================================
# Public API
# ============================================================================


def create_mysql_connection(
    host: str,
    *,
    user: Optional[str] = None,
    password: Optional[str] = None,
    database: Optional[str] = None,
    port: int = 3306,
    module: Optional[object] = None,
    **kwargs: Any,
) -> Any:
    """Create a MySQL connection using PyMySQL."""
    host = normalize_non_empty_str(host, field='host')
    user = normalize_optional_str(user, field='user')
    password = normalize_optional_str(password, field='password')
    database = normalize_optional_str(database, field='database')
    if not isinstance(port, int) or port <= 0:
        raise ValueError('port must be a positive integer')
    driver = module or _MYSQL.require('mysql')
    connect = getattr(driver, 'connect', None)
    if not callable(connect):
        raise TypeError('pymysql connect function not found')
    return connect(
        host=host,
        user=user,
        password=password,
        database=database,
        port=port,
        **kwargs,
    )


def create_mysql_pool(
    host: str,
    *,
    user: Optional[str] = None,
    password: Optional[str] = None,
    database: Optional[str] = None,
    port: int = 3306,
    max_size: int = 5,
    keepalive_s: Optional[float] = None,
    module: Optional[object] = None,
    **kwargs: Any,
) -> ResourcePool:
    """Create a simple MySQL connection pool."""

    def factory() -> Any:
        return create_mysql_connection(
            host,
            user=user,
            password=password,
            database=database,
            port=port,
            module=module,
            **kwargs,
        )

    return ResourcePool(factory, max_size=max_size, keepalive_s=keepalive_s)
