"""Tests for DolphinDB `Session(...)` argument projection."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_adapters.database.dolphindb.config.connection.session import PROTOCOL_DDB
from di_effect_adapters.database.dolphindb.config.connection.session import DdbSessionOptions
from di_effect_adapters.database.dolphindb.config.connection.session import session_argument_items
from tests._dolphindb_config_builders import build_ddb_connection_config

# ============================================================================
# Tests
# ============================================================================


def test_session_argument_items_emit_explicit_non_default_fields() -> None:
    config = build_ddb_connection_config(
        session=DdbSessionOptions(
            keep_alive_time=45,
            enable_ssl=True,
            enable_async=True,
            enable_chunk_granularity_config=True,
            compress=True,
            protocol=PROTOCOL_DDB,
            python=True,
            show_output=False,
            sql_std="Oracle",
            parser="python",
        )
    )

    assert session_argument_items(config) == (
        ("enableSSL", True),
        ("enableASYNC", True),
        ("enableChunkGranularityConfig", True),
        ("compress", True),
        ("python", True),
        ("show_output", False),
        ("keepAliveTime", 45),
        ("protocol", PROTOCOL_DDB),
        ("sqlStd", "Oracle"),
        ("parser", "python"),
    )


def test_session_argument_items_omit_default_booleans() -> None:
    config = build_ddb_connection_config(session=DdbSessionOptions())

    assert session_argument_items(config) == ()
