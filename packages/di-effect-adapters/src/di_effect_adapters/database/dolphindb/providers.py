"""DolphinDB dependency-injection providers.

Responsibility: Wire DI providers for DolphinDB adapters.
Usage: Use in dependency injection registries.
Boundary: No session or pool implementation logic.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import cast

from di_effect_adapters.database.dolphindb.config.connection.profile import DdbConnectionConfig
from di_effect_adapters.database.dolphindb.config.session_reuse import DdbSessionReuseConfig
from di_effect_adapters.database.dolphindb.sessions.protocol import DolphinDbClient
from di_effect_adapters.database.dolphindb.sessions.reuse.client import DolphinDbSessionReuseClient
from di_effect_adapters.database.dolphindb.sessions.reuse.pool import DolphinDbSessionReusePool
from di_effect_adapters.database.dolphindb.sessions.wrapper import DolphinDbSession
from di_effect_core.markers.injection import Inject
from di_effect_core.runtime.di import di

# ============================================================================
# Public API
# ============================================================================


@di.pure
def dolphindb_client(configuration: Inject[DdbConnectionConfig]) -> DolphinDbClient:
    """Provide a DolphinDB client from configuration."""
    resolved = cast('DdbConnectionConfig', configuration)
    return DolphinDbSession(resolved)


@di.pure
def dolphindb_session_reuse_pool(
    configuration: Inject[DdbSessionReuseConfig],
) -> DolphinDbSessionReusePool:
    """Provide a DolphinDB session-reuse pool from configuration."""
    resolved = cast('DdbSessionReuseConfig', configuration)
    return DolphinDbSessionReusePool(resolved)


@di.pure
def dolphindb_session_reuse_client(pool: Inject[DolphinDbSessionReusePool]) -> DolphinDbClient:
    """Provide a DolphinDB client backed by a session-reuse pool."""
    resolved = cast('DolphinDbSessionReusePool', pool)
    return DolphinDbSessionReuseClient(resolved)
