"""MySQL adapter helpers for di-effect.

Responsibility: Adapt mySQL adapter helpers for di-effect.
Usage: Use to bridge external systems into di-effect.
Boundary: No orchestration or lifecycle management beyond the adapter surface.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional
from typing import Tuple
from typing import Type

from di_effect_adapters.database.resource_pool import ResourcePool
from di_effect_adapters.integrations.dependencies import adapter_optional_dependency
from di_effect_adapters.integrations.registry import DEPENDENCY_MYSQL
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.normalize.strings import normalize_optional_str
from di_effect_core.optional.core import require_callable

# ============================================================================
# Types and Constants
# ============================================================================

_MYSQL = adapter_optional_dependency(DEPENDENCY_MYSQL)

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
    **kwargs: object,
) -> object:
    """Create a MySQL connection using PyMySQL."""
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


def mysql_connection_error_types(
    *,
    module: Optional[object] = None,
) -> Tuple[Type[BaseException], ...]:
    """Return provider-native MySQL connection exception types."""
    driver = module or _MYSQL.require('mysql')
    error_type = getattr(driver, 'MySQLError', None)
    if isinstance(error_type, type) and issubclass(error_type, BaseException):
        return (error_type,)
    return (OSError, RuntimeError)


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
    **kwargs: object,
) -> ResourcePool:
    """Create a simple MySQL connection pool."""

    def factory() -> object:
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
