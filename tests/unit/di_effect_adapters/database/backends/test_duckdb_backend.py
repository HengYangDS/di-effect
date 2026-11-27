"""Tests for DuckDB connector helpers."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_adapters.database.backends.duckdb import create_duckdb_connection

# ============================================================================
# Tests
# ============================================================================


def test_create_duckdb_connection_uses_connect() -> None:
    calls = []

    class FakeDuckDB:
        @staticmethod
        def connect(path: object, **kwargs: object) -> str:
            calls.append((path, kwargs))
            return "duckdb"

    result = create_duckdb_connection(
        " analytics.db ",
        module=FakeDuckDB,
        read_only=True,
    )

    assert result == "duckdb"
    assert calls == [("analytics.db", {"read_only": True})]


def test_create_duckdb_connection_requires_connect() -> None:
    class FakeDuckDB:
        connect = None

    with pytest.raises(AttributeError):
        create_duckdb_connection("analytics.db", module=FakeDuckDB)
