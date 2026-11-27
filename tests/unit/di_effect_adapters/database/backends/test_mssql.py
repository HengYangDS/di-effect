"""Tests for MSSQL connector helpers."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_adapters.database.backends.mssql import create_mssql_connection
from di_effect_adapters.database.backends.mssql import create_mssql_pool

# ============================================================================
# Tests
# ============================================================================


def test_create_mssql_connection_uses_connect() -> None:
    calls = []

    class FakeOdbc:
        @staticmethod
        def connect(dsn: object, **kwargs: object) -> str:
            calls.append((dsn, kwargs))
            return "mssql"

    result = create_mssql_connection(
        "Driver=SQL;",
        module=FakeOdbc,
        autocommit=True,
    )

    assert result == "mssql"
    assert calls == [("Driver=SQL;", {"autocommit": True})]


def test_create_mssql_connection_requires_connect() -> None:
    class FakeOdbc:
        connect = None

    with pytest.raises(AttributeError):
        create_mssql_connection("Driver=SQL;", module=FakeOdbc)


def test_create_mssql_pool_reuses_connections() -> None:
    calls = []

    class FakeOdbc:
        @staticmethod
        def connect(dsn: object, **kwargs: object) -> str:
            calls.append((dsn, kwargs))
            return f"conn-{len(calls)}"

    pool = create_mssql_pool("Driver=SQL;", module=FakeOdbc, max_size=1)
    first = pool.acquire()
    pool.release(first)
    second = pool.acquire()

    assert first == second
    pool.release(second)
