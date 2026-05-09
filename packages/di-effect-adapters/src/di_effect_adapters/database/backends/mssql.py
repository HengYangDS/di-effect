"""MSSQL adapter helpers for di-effect.

Responsibility: Adapt MSSQL adapter helpers for di-effect.
Usage: Use to bridge external systems into di-effect.
Boundary: No orchestration or lifecycle management beyond the adapter surface.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional

from di_effect_adapters.database.resource_pool import ResourcePool
from di_effect_adapters.integrations.dependencies import adapter_optional_dependency
from di_effect_adapters.integrations.registry import DEPENDENCY_MSSQL
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.optional.core import require_callable

# ============================================================================
# Types and Constants
# ============================================================================

_MSSQL = adapter_optional_dependency(DEPENDENCY_MSSQL)

# ============================================================================
# Public API
# ============================================================================


def create_mssql_connection(
    dsn: str,
    *,
    module: Optional[object] = None,
    **kwargs: object,
) -> object:
    """Create an MSSQL connection using pyodbc."""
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
    **kwargs: object,
) -> ResourcePool:
    """Create a simple MSSQL connection pool."""

    def factory() -> object:
        return create_mssql_connection(dsn, module=module, **kwargs)

    return ResourcePool(factory, max_size=max_size, keepalive_s=keepalive_s)
