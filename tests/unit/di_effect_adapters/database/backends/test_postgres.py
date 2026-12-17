"""Tests for PostgreSQL connector helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib

import pytest

import di_effect_adapters.database.backends.postgres as postgres_module
from di_effect_adapters.database.backends.postgres import create_postgres_connection
from di_effect_adapters.database.backends.postgres import create_postgres_pool

# ============================================================================
# Tests
# ============================================================================


def test_create_postgres_connection_uses_connect() -> None:
    calls = []

    class FakePsycopg:
        @staticmethod
        def connect(dsn: object, **kwargs: object) -> str:
            calls.append((dsn, kwargs))
            return "pg"

    result = create_postgres_connection(
        " postgres://demo ",
        module=FakePsycopg,
        application_name="app",
    )

    assert result == "pg"
    assert calls == [("postgres://demo", {"application_name": "app"})]


def test_create_postgres_connection_requires_connect() -> None:
    class FakePsycopg:
        connect = None

    with pytest.raises(AttributeError):
        create_postgres_connection("postgres://demo", module=FakePsycopg)


def test_create_postgres_pool_uses_pool_factory() -> None:
    calls = []

    class FakePool:
        def __init__(self, minconn: object, maxconn: object, dsn: object, **kwargs: object) -> None:
            calls.append((minconn, maxconn, dsn, kwargs))

    class FakePsycopg:
        class pool:
            ThreadedConnectionPool = FakePool

    pool = create_postgres_pool(
        " postgres://demo ",
        min_size=1,
        max_size=2,
        module=FakePsycopg,
    )

    assert isinstance(pool, FakePool)
    assert calls == [(1, 2, "postgres://demo", {})]


def test_create_postgres_pool_rejects_invalid_sizes() -> None:
    with pytest.raises(ValueError):
        create_postgres_pool("postgres://demo", min_size=0, max_size=1, module=object())
    with pytest.raises(ValueError):
        create_postgres_pool("postgres://demo", min_size=1, max_size=0, module=object())
    with pytest.raises(ValueError):
        create_postgres_pool("postgres://demo", min_size=2, max_size=1, module=object())


def test_create_postgres_pool_requires_factory() -> None:
    class FakePsycopg:
        pool = None

    with pytest.raises(AttributeError):
        create_postgres_pool("postgres://demo", module=FakePsycopg, pool_factory=None)


def test_create_postgres_pool_loads_pool_submodule_when_driver_has_no_pool_attr(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls = []

    class FakePool:
        def __init__(self, minconn: object, maxconn: object, dsn: object, **kwargs: object) -> None:
            calls.append((minconn, maxconn, dsn, kwargs))

    class FakePoolModule:
        ThreadedConnectionPool = FakePool

    class FakeDriver:
        pass

    driver = FakeDriver()
    driver.__name__ = "fake_psycopg"

    class FakeOptional:
        def require(self, _feature: str = "") -> object:
            return driver

    def fake_import_module(name: str) -> object:
        if name != "fake_psycopg.pool":
            raise AssertionError(f"unexpected import: {name}")
        return FakePoolModule

    monkeypatch.setattr(postgres_module, "_POSTGRES", FakeOptional())
    monkeypatch.setattr(importlib, "import_module", fake_import_module)

    pool = create_postgres_pool("postgres://demo", min_size=1, max_size=2)

    assert isinstance(pool, FakePool)
    assert calls == [(1, 2, "postgres://demo", {})]
