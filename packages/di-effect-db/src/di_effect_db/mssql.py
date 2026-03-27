"""MSSQL adapter helpers for di-effect.

Responsibility: Adapt MSSQL adapter helpers for di-effect.
Usage: Use to bridge external systems into di-effect.
Boundary: No orchestration or lifecycle management beyond the adapter surface.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Optional

from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.optional.core import optional
from di_effect_core.optional.core import require_callable
from di_effect_db.sessions.pool import ResourcePool

# ============================================================================
# Dependency Guard
# ============================================================================

_MSSQL = optional('pyodbc')

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'create_mssql_connection',
    'create_mssql_pool',
]

# ============================================================================
# Public API
# ============================================================================


def create_mssql_connection(
    dsn: str,
    *,
    module: Optional[object] = None,
    **kwargs: Any,
) -> Any:
    """Create an MSSQL connection using pyodbc.

    Args:
        dsn (str): Connection DSN or connection string.
        module (Optional[object]): Optional pyodbc module override.
        **kwargs (Any): Extra keyword arguments forwarded to `pyodbc.connect`.

    Returns:
        Any: Database connection object returned by the driver.
    """
    dsn = normalize_non_empty_str(dsn, field='dsn')
    driver = module or _MSSQL.require('mssql')
    connect = getattr(driver, 'connect', None)
    connect = require_callable(connect, message='pyodbc connect function not found')
    return connect(dsn, **kwargs)


def create_mssql_pool(
    dsn: str,
    *,
    max_size: int = 5,
    keepalive_s: Optional[float] = None,
    module: Optional[object] = None,
    **kwargs: Any,
) -> ResourcePool:
    """Create a simple MSSQL connection pool.

    Args:
        dsn (str): Connection DSN or connection string.
        max_size (int): Maximum pool size.
        keepalive_s (Optional[float]): Optional keepalive period in seconds.
        module (Optional[object]): Optional pyodbc module override.
        **kwargs (Any): Extra keyword arguments forwarded to connection creation.

    Returns:
        ResourcePool: Pool that opens MSSQL connections on demand.
    """

    def factory() -> Any:
        return create_mssql_connection(dsn, module=module, **kwargs)

    return ResourcePool(factory, max_size=max_size, keepalive_s=keepalive_s)
