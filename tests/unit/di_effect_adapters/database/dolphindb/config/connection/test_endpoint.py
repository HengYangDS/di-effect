"""Tests for DolphinDB endpoint config."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_adapters.database.dolphindb.config.connection.endpoint import DdbEndpoint

# ============================================================================
# Tests
# ============================================================================


def test_endpoint_normalizes_address_and_credentials() -> None:
    endpoint = DdbEndpoint(
        ' ddb://localhost:8848 ',
        user=' user ',
        password=' pass ',
    )

    assert endpoint.address == 'ddb://localhost:8848'
    assert endpoint.user == 'user'
    assert endpoint.password == 'pass'


def test_endpoint_parses_host_and_port_from_address() -> None:
    endpoint = DdbEndpoint('ddb://localhost:8848')

    assert endpoint.host == 'localhost'
    assert endpoint.port == 8848


def test_endpoint_supports_host_port_without_scheme() -> None:
    endpoint = DdbEndpoint('localhost:8848')

    assert endpoint.host == 'localhost'
    assert endpoint.port == 8848


def test_endpoint_keeps_non_numeric_port_as_address_only() -> None:
    endpoint = DdbEndpoint('ddb://localhost:abc')

    assert endpoint.address == 'ddb://localhost:abc'
    assert endpoint.host == 'localhost'
    assert endpoint.port is None
