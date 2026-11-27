"""Tests for MySQL connector helpers."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_adapters.database.backends.mysql import create_mysql_connection
from di_effect_adapters.database.backends.mysql import create_mysql_pool
from di_effect_adapters.database.backends.mysql import mysql_connection_error_types

# ============================================================================
# Tests
# ============================================================================


def test_create_mysql_connection_uses_connect() -> None:
    calls = []

    class FakeMySQL:
        @staticmethod
        def connect(**kwargs: object) -> str:
            calls.append(kwargs)
            return "mysql"

    result = create_mysql_connection(
        "localhost",
        user="root",
        password="secret",
        database="db",
        port=3307,
        module=FakeMySQL,
        charset="utf8",
    )

    assert result == "mysql"
    assert calls == [
        {
            "host": "localhost",
            "user": "root",
            "password": "secret",
            "database": "db",
            "port": 3307,
            "charset": "utf8",
        }
    ]


def test_create_mysql_pool_reuses_connections() -> None:
    calls = []

    class FakeMySQL:
        @staticmethod
        def connect(**kwargs: object) -> str:
            calls.append(kwargs)
            return f"conn-{len(calls)}"

    pool = create_mysql_pool("localhost", module=FakeMySQL, max_size=1)
    first = pool.acquire()
    pool.release(first)
    second = pool.acquire()

    assert first == second
    pool.release(second)


def test_create_mysql_connection_rejects_bad_port() -> None:
    with pytest.raises(ValueError):
        create_mysql_connection("localhost", port=0, module=object())


def test_mysql_connection_error_types_prefers_provider_error() -> None:
    class ProviderError(Exception):
        pass

    class FakeMySQL:
        MySQLError = ProviderError

    assert mysql_connection_error_types(module=FakeMySQL) == (ProviderError,)
