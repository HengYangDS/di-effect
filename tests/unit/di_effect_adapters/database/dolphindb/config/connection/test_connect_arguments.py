"""Tests for DolphinDB `Session.connect(...)` argument projection."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_adapters.database.dolphindb.config.connection.connect import DdbConnectOptions
from di_effect_adapters.database.dolphindb.config.connection.connect import connect_argument_items
from tests.unit.di_effect_adapters.database.dolphindb.helpers.config import (
    build_ddb_connection_config,
)

# ============================================================================
# Tests
# ============================================================================


def test_connect_argument_items_emit_effective_connect_kwargs() -> None:
    config = build_ddb_connection_config(
        connect=DdbConnectOptions(
            startup='go',
            high_availability_sites=('host-a:8848',),
            keep_alive_time=90,
            try_reconnect_nums=2,
            read_timeout=5,
            write_timeout=7,
        )
    )

    assert connect_argument_items(config) == (
        ('startup', 'go'),
        ('highAvailability', True),
        ('highAvailabilitySites', ('host-a:8848',)),
        ('keepAliveTime', 90),
        ('tryReconnectNums', 2),
        ('readTimeout', 5),
        ('writeTimeout', 7),
    )


def test_connect_argument_items_enable_reconnect_for_non_ha_retries() -> None:
    config = build_ddb_connection_config(connect=DdbConnectOptions(try_reconnect_nums=2))

    assert connect_argument_items(config) == (
        ('reconnect', True),
        ('tryReconnectNums', 2),
    )
