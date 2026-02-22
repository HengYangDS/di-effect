"""DolphinDB DI providers for di-effect.

Responsibility: Wire DI providers for DolphinDB adapters.
Usage: Use in dependency injection registries.
Boundary: No session or pool implementation logic.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.markers.injection import Inject
from di_effect_core.runtime.di import di
from di_effect_db.dolphindb.client import DolphinDbClient
from di_effect_db.dolphindb.client import DolphinDbSession
from di_effect_db.dolphindb.config import DdbConfig
from di_effect_db.dolphindb.config import DdbPoolConfig
from di_effect_db.dolphindb.pool import DolphinDbPooledClient
from di_effect_db.dolphindb.pool import DolphinDbSessionPool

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
    """Provide a DolphinDB client from configuration."""
    return DolphinDbSession(
        configuration.url,
        user=configuration.user,
        password=configuration.password,
    )


@di.pure
def dolphindb_pool(configuration: Inject[DdbPoolConfig]) -> DolphinDbSessionPool:
    """Provide a DolphinDB session pool from configuration."""
    return DolphinDbSessionPool(
        configuration.url,
        user=configuration.user,
        password=configuration.password,
        max_size=configuration.pool_size,
        keepalive_s=configuration.keepalive_s or 0.0,
    )


@di.pure
def dolphindb_pooled_client(pool: Inject[DolphinDbSessionPool]) -> DolphinDbClient:
    """Provide a pooled DolphinDB client from a session pool."""
    return DolphinDbPooledClient(pool)
