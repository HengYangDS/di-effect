"""PostgreSQL adapter helpers for di-effect.

Responsibility: Adapt postgreSQL adapter helpers for di-effect.
Usage: Use to bridge external systems into di-effect.
Boundary: No orchestration or lifecycle management beyond the adapter surface.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Callable
from typing import Optional

from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.optional.core import optional
from di_effect_core.optional.core import require_callable

# ============================================================================
# Dependency Guard
# ============================================================================

_POSTGRES = optional('psycopg2-binary', import_path='psycopg2')

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'create_postgres_connection',
    'create_postgres_pool',
]

# ============================================================================
# Public API
# ============================================================================


def create_postgres_connection(
    dsn: str,
    *,
    module: Optional[object] = None,
    **kwargs: Any,
) -> Any:
    """Create a PostgreSQL connection using psycopg2.

    Args:
        dsn (str): PostgreSQL DSN string.
        module (Optional[object]): Optional psycopg2 module override.
        **kwargs (Any): Extra keyword arguments forwarded to `psycopg2.connect`.

    Returns:
        Any: Database connection object returned by the driver.
    """
    dsn = normalize_non_empty_str(dsn, field='dsn')
    driver = module or _POSTGRES.require('postgres')
    connect = getattr(driver, 'connect', None)
    connect = require_callable(connect, message='psycopg2 connect function not found')
    return connect(dsn, **kwargs)


def create_postgres_pool(
    dsn: str,
    *,
    min_size: int = 1,
    max_size: int = 5,
    module: Optional[object] = None,
    pool_factory: Optional[Callable[..., Any]] = None,
    **kwargs: Any,
) -> Any:
    """Create a PostgreSQL connection pool using psycopg2.pool.

    Args:
        dsn (str): PostgreSQL DSN string.
        min_size (int): Minimum pool size.
        max_size (int): Maximum pool size.
        module (Optional[object]): Optional psycopg2 module override.
        pool_factory (Optional[Callable[..., Any]]): Optional pool factory override.
        **kwargs (Any): Extra keyword arguments forwarded to pool construction.

    Returns:
        Any: Connection pool returned by the selected factory.

    Raises:
        ValueError: If pool sizes are invalid.
    """
    dsn = normalize_non_empty_str(dsn, field='dsn')
    if not isinstance(min_size, int) or min_size <= 0:
        raise ValueError('min_size must be a positive integer')
    if not isinstance(max_size, int) or max_size <= 0:
        raise ValueError('max_size must be a positive integer')
    if min_size > max_size:
        raise ValueError('min_size cannot exceed max_size')
    driver = module or _POSTGRES.require('postgres')
    pool_module = getattr(driver, 'pool', None)
    factory = pool_factory
    if factory is None and pool_module is not None:
        factory = getattr(pool_module, 'ThreadedConnectionPool', None) or getattr(
            pool_module, 'SimpleConnectionPool', None
        )
    factory = require_callable(factory, message='psycopg2 pool factory not found')
    return factory(min_size, max_size, dsn, **kwargs)
