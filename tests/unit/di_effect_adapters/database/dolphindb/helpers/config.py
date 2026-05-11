"""Shared DolphinDB test helpers for config builders."""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional

from di_effect_adapters.database.dolphindb.config.connection.connect import DdbConnectOptions
from di_effect_adapters.database.dolphindb.config.connection.endpoint import DdbEndpoint
from di_effect_adapters.database.dolphindb.config.connection.profile import DdbConnectionConfig
from di_effect_adapters.database.dolphindb.config.connection.session import DdbSessionOptions
from di_effect_adapters.database.dolphindb.config.session_reuse import DdbSessionReuseConfig
from di_effect_adapters.database.dolphindb.config.session_reuse import DdbSessionReuseOptions

# ============================================================================
# Test Data
# ============================================================================

DDB_RESOURCE_URI = 'res://di-effect/examples/ddb/examples/orders/derive_orders@v1'

# ============================================================================
# Private Helpers
# ============================================================================


def build_ddb_connection_config(
    address: str = 'ddb://localhost',
    *,
    user: Optional[str] = None,
    password: Optional[str] = None,
    session: Optional[DdbSessionOptions] = None,
    connect: Optional[DdbConnectOptions] = None,
) -> DdbConnectionConfig:
    """Build one DolphinDB session config for tests."""
    if session is None:
        session = DdbSessionOptions()
    if connect is None:
        connect = DdbConnectOptions()
    return DdbConnectionConfig(
        endpoint=DdbEndpoint(address, user=user, password=password),
        session=session,
        connect=connect,
    )


def build_ddb_session_reuse_config(
    address: str = 'ddb://localhost',
    *,
    user: Optional[str] = None,
    password: Optional[str] = None,
    session: Optional[DdbSessionOptions] = None,
    connect: Optional[DdbConnectOptions] = None,
    connection: Optional[DdbConnectionConfig] = None,
    max_size: int = 5,
    keepalive_s: float = 0.0,
) -> DdbSessionReuseConfig:
    """Build one DolphinDB session-reuse config for tests."""
    if connection is None:
        connection = build_ddb_connection_config(
            address,
            user=user,
            password=password,
            session=session,
            connect=connect,
        )
    return DdbSessionReuseConfig(
        connection=connection,
        reuse=DdbSessionReuseOptions(max_size=max_size, keepalive_s=keepalive_s),
    )
