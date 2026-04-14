"""DolphinDB DI providers for di-effect.

Responsibility: Wire DI providers for DolphinDB adapters.
Usage: Use in dependency injection registries.
Boundary: No session or pool implementation logic.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import cast

from di_effect_core.markers.injection import Inject
from di_effect_core.runtime.di import di
from di_effect_adapters.db.dolphindb.client import DolphinDbClient
from di_effect_adapters.db.dolphindb.client import DolphinDbSession
from di_effect_adapters.db.dolphindb.config import DdbConfig
from di_effect_adapters.db.dolphindb.config import DdbPoolConfig
from di_effect_adapters.db.dolphindb.pool import DolphinDbPooledClient
from di_effect_adapters.db.dolphindb.pool import DolphinDbSessionPool

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'dolphindb_client',
    'dolphindb_pool',
    'dolphindb_pooled_client',
]

# ============================================================================
# Public API
# ============================================================================


@di.pure
def dolphindb_client(configuration: Inject[DdbConfig]) -> DolphinDbClient:
    """Provide a DolphinDB client from configuration.

    Args:
        configuration (Inject[DdbConfig]): Injected DolphinDB client configuration.

    Returns:
        DolphinDbClient: Configured DolphinDB client.
    """
    resolved = cast(DdbConfig, configuration)
    return DolphinDbSession(
        resolved.url,
        user=resolved.user,
        password=resolved.password,
    )


@di.pure
def dolphindb_pool(configuration: Inject[DdbPoolConfig]) -> DolphinDbSessionPool:
    """Provide a DolphinDB session pool from configuration.

    Args:
        configuration (Inject[DdbPoolConfig]): Injected DolphinDB pool configuration.

    Returns:
        DolphinDbSessionPool: Configured DolphinDB session pool.
    """
    resolved = cast(DdbPoolConfig, configuration)
    return DolphinDbSessionPool(
        resolved.url,
        user=resolved.user,
        password=resolved.password,
        max_size=resolved.pool_size,
        keepalive_s=resolved.keepalive_s or 0.0,
    )


@di.pure
def dolphindb_pooled_client(pool: Inject[DolphinDbSessionPool]) -> DolphinDbClient:
    """Provide a pooled DolphinDB client from a session pool.

    Args:
        pool (Inject[DolphinDbSessionPool]): Injected DolphinDB session pool.

    Returns:
        DolphinDbClient: Pooled DolphinDB client wrapper.
    """
    resolved = cast(DolphinDbSessionPool, pool)
    return DolphinDbPooledClient(resolved)
