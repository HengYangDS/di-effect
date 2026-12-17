"""PostgreSQL adapter helpers for di-effect.

Responsibility: Adapt postgreSQL adapter helpers for di-effect.
Usage: Use to bridge external systems into di-effect.
Boundary: No orchestration or lifecycle management beyond the adapter surface.
"""

# ============================================================================
# Imports
# ============================================================================

import importlib
from collections.abc import Callable

from di_effect_adapters.integrations.dependencies import adapter_optional_dependency
from di_effect_adapters.integrations.registry import DEPENDENCY_POSTGRES
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.optional.core import require_callable

# ============================================================================
# Types and Constants
# ============================================================================

_POSTGRES = adapter_optional_dependency(DEPENDENCY_POSTGRES)

# ============================================================================
# Public API
# ============================================================================


def create_postgres_connection(
    dsn: str,
    *,
    module: object | None = None,
    **kwargs: object,
) -> object:
    """Create a PostgreSQL connection using psycopg2."""
    dsn = normalize_non_empty_str(dsn, field="dsn")
    driver = module if module is not None else _POSTGRES.require("postgres")
    connect = getattr(driver, "connect", None)
    connect = require_callable(connect, message="psycopg2 connect function not found")
    return connect(dsn, **kwargs)


def create_postgres_pool(
    dsn: str,
    *,
    min_size: int = 1,
    max_size: int = 5,
    module: object | None = None,
    pool_factory: Callable[..., object] | None = None,
    **kwargs: object,
) -> object:
    """Create a PostgreSQL connection pool using psycopg2.pool."""
    dsn = normalize_non_empty_str(dsn, field="dsn")
    if not isinstance(min_size, int) or min_size <= 0:
        raise ValueError("min_size must be a positive integer")
    if not isinstance(max_size, int) or max_size <= 0:
        raise ValueError("max_size must be a positive integer")
    if min_size > max_size:
        raise ValueError("min_size cannot exceed max_size")
    driver = module if module is not None else _POSTGRES.require("postgres")
    pool_module = getattr(driver, "pool", None)
    if pool_module is None and module is None:
        driver_name = getattr(driver, "__name__", None)
        if driver_name:
            pool_module = importlib.import_module(f"{driver_name}.pool")
    factory = pool_factory
    if factory is None and pool_module is not None:
        factory = getattr(pool_module, "ThreadedConnectionPool", None) or getattr(
            pool_module, "SimpleConnectionPool", None
        )
    factory = require_callable(factory, message="psycopg2 pool factory not found")
    return factory(min_size, max_size, dsn, **kwargs)
