"""Tests for DolphinDB `Session(...)` options."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_adapters.database.dolphindb.config.connection.session import PROTOCOL_ARROW
from di_effect_adapters.database.dolphindb.config.connection.session import PROTOCOL_DDB
from di_effect_adapters.database.dolphindb.config.connection.session import PROTOCOL_DEFAULT
from di_effect_adapters.database.dolphindb.config.connection.session import DdbSessionOptions

# ============================================================================
# Tests
# ============================================================================


def test_session_options_normalize_fields() -> None:
    options = DdbSessionOptions(
        keep_alive_time=30,
        enable_ssl=True,
        enable_async=True,
        enable_chunk_granularity_config=True,
        compress=True,
        protocol=PROTOCOL_DDB,
        python=False,
        show_output=False,
        sql_std=" Oracle ",
        parser=" parser-mode ",
    )

    assert options.keep_alive_time == 30
    assert options.enable_ssl is True
    assert options.enable_async is True
    assert options.enable_chunk_granularity_config is True
    assert options.compress is True
    assert options.enable_pickle is None
    assert options.protocol == PROTOCOL_DDB
    assert options.python is False
    assert options.show_output is False
    assert options.sql_std == "Oracle"
    assert options.parser == "parser-mode"


def test_session_options_accept_protocol_default_with_compression() -> None:
    options = DdbSessionOptions(compress=True, protocol=PROTOCOL_DEFAULT)

    assert options.compress is True
    assert options.protocol == PROTOCOL_DEFAULT


def test_session_options_reject_non_ddb_protocol_with_compression() -> None:
    with pytest.raises(ValueError, match="PROTOCOL_DDB"):
        DdbSessionOptions(compress=True, protocol=PROTOCOL_ARROW)


def test_session_options_accept_retired_enable_pickle_false_for_compression() -> None:
    options = DdbSessionOptions(compress=True, enable_pickle=False)

    assert options.compress is True
    assert options.enable_pickle is False


def test_session_options_reject_ambiguous_compression_without_selector() -> None:
    with pytest.raises(ValueError, match="explicit protocol selector"):
        DdbSessionOptions(compress=True)


def test_session_options_reject_mixed_protocol_selectors() -> None:
    with pytest.raises(ValueError, match="mutually exclusive"):
        DdbSessionOptions(protocol=PROTOCOL_DDB, enable_pickle=False)


def test_session_options_reject_conflicting_python_parser_mode() -> None:
    with pytest.raises(ValueError, match="non-Python parser"):
        DdbSessionOptions(python=True, parser="dolphindb")
