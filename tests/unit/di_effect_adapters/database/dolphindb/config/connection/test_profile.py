"""Tests for DolphinDB aggregate connection profile."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_adapters.database.dolphindb.config.connection.connect import DdbConnectOptions
from di_effect_adapters.database.dolphindb.config.connection.profile import DdbConnectionConfig
from di_effect_adapters.database.dolphindb.config.connection.session import DdbSessionOptions

# ============================================================================
# Tests
# ============================================================================


def test_ddb_connection_config_converts_string_endpoint() -> None:
    config = DdbConnectionConfig(endpoint='ddb://localhost:8848')

    assert config.endpoint.address == 'ddb://localhost:8848'


def test_ddb_connection_config_preserves_explicit_option_groups() -> None:
    config = DdbConnectionConfig(
        endpoint='ddb://localhost:8848',
        session=DdbSessionOptions(keep_alive_time=45),
        connect=DdbConnectOptions(startup=' init '),
    )

    assert config.session.keep_alive_time == 45
    assert config.connect.startup == 'init'


def test_ddb_connection_config_rejects_invalid_endpoint_input() -> None:
    with pytest.raises(TypeError, match='endpoint must be a DdbEndpoint'):
        DdbConnectionConfig(endpoint=object())  # type: ignore[arg-type]
