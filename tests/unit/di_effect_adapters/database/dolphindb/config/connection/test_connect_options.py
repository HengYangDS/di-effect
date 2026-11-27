"""Tests for DolphinDB `Session.connect(...)` option normalization."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_adapters.database.dolphindb.config.connection.connect import DdbConnectOptions

# ============================================================================
# Tests
# ============================================================================


def test_connect_options_normalize_fields() -> None:
    options = DdbConnectOptions(
        startup=" init ",
        high_availability_sites=(" host-a:8848 ", "host-b:8848"),
        keep_alive_time=90,
        reconnect=True,
        try_reconnect_nums=2,
        read_timeout=5,
        write_timeout=7,
    )

    assert options.startup == "init"
    assert options.high_availability is True
    assert options.high_availability_sites == ("host-a:8848", "host-b:8848")
    assert options.keep_alive_time == 90
    assert options.reconnect is True
    assert options.try_reconnect_nums == 2
    assert options.read_timeout == 5
    assert options.write_timeout == 7


def test_connect_options_reject_empty_sites() -> None:
    with pytest.raises(ValueError, match="must not be empty"):
        DdbConnectOptions(high_availability_sites=())
