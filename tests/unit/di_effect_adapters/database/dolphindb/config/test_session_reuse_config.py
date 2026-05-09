"""Tests for DolphinDB session-reuse config."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_adapters.database.dolphindb.config.connection.connect import DdbConnectOptions
from di_effect_adapters.database.dolphindb.config.connection.endpoint import DdbEndpoint
from di_effect_adapters.database.dolphindb.config.connection.session import DdbSessionOptions
from di_effect_adapters.database.dolphindb.config.session_reuse import DdbSessionReuseConfig
from tests.unit.di_effect_adapters.database.dolphindb.helpers.config import (
    build_ddb_session_reuse_config,
)

# ============================================================================
# Tests
# ============================================================================


def test_pool_config_converts_endpoint_connection() -> None:
    config = DdbSessionReuseConfig(connection=DdbEndpoint('ddb://localhost:8848'))

    assert config.connection.endpoint.address == 'ddb://localhost:8848'
    assert config.reuse.max_size == 5
    assert config.reuse.keepalive_s == 0.0


def test_pool_config_normalizes_connection_and_pool_fields() -> None:
    pool_config = build_ddb_session_reuse_config(
        ' ddb://localhost:8848 ',
        user=' user ',
        password=' pass ',
        session=DdbSessionOptions(keep_alive_time=30),
        connect=DdbConnectOptions(
            startup=' init ',
            high_availability_sites=(' host1:8848 ',),
            reconnect=True,
        ),
        max_size=3,
        keepalive_s=1,
    )

    assert pool_config.connection.endpoint.address == 'ddb://localhost:8848'
    assert pool_config.connection.endpoint.user == 'user'
    assert pool_config.connection.endpoint.password == 'pass'
    assert pool_config.connection.connect.startup == 'init'
    assert pool_config.connection.connect.high_availability_sites == ('host1:8848',)
    assert pool_config.connection.connect.reconnect is True
    assert pool_config.connection.session.keep_alive_time == 30
    assert pool_config.reuse.max_size == 3
    assert pool_config.reuse.keepalive_s == 1.0


def test_pool_config_rejects_invalid_connection_input() -> None:
    with pytest.raises(TypeError, match='connection must be a DdbConnectionConfig'):
        DdbSessionReuseConfig(connection=object())  # type: ignore[arg-type]
