"""MySQL adapter helpers for di-effect.

Responsibility: Adapt mySQL adapter helpers for di-effect.
Usage: Use to bridge external systems into di-effect.
Boundary: No orchestration or lifecycle management beyond the adapter surface.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Optional

from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.normalize.strings import normalize_optional_str
from di_effect_core.optional.core import optional
from di_effect_core.optional.core import require_callable
from di_effect_db.sessions.pool import ResourcePool

# ============================================================================
# Dependency Guard
# ============================================================================

_MYSQL = optional('pymysql')

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'create_mysql_connection',
    'create_mysql_pool',
]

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
    """Create a MySQL connection using PyMySQL.

    Args:
        host (str): Database host name.
        user (Optional[str]): Optional database user.
        password (Optional[str]): Optional database password.
        database (Optional[str]): Optional database name.
        port (int): Database port.
        module (Optional[object]): Optional PyMySQL module override.
        **kwargs (Any): Extra keyword arguments forwarded to `pymysql.connect`.

    Returns:
        Any: Database connection object returned by the driver.

    Raises:
        ValueError: If the port is not a positive integer.
    """
    host = normalize_non_empty_str(host, field='host')
    user = normalize_optional_str(user, field='user')
    password = normalize_optional_str(password, field='password')
    database = normalize_optional_str(database, field='database')
    if not isinstance(port, int) or port <= 0:
        raise ValueError('port must be a positive integer')
    driver = module or _MYSQL.require('mysql')
    connect = getattr(driver, 'connect', None)
    connect = require_callable(connect, message='pymysql connect function not found')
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
    """Create a simple MySQL connection pool.

    Args:
        host (str): Database host name.
        user (Optional[str]): Optional database user.
        password (Optional[str]): Optional database password.
        database (Optional[str]): Optional database name.
        port (int): Database port.
        max_size (int): Maximum pool size.
        keepalive_s (Optional[float]): Optional keepalive period in seconds.
        module (Optional[object]): Optional PyMySQL module override.
        **kwargs (Any): Extra keyword arguments forwarded to connection creation.

    Returns:
        ResourcePool: Pool that opens MySQL connections on demand.
    """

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
