"""Tests for ADBC dependency loading and connection setup."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_adapters.database.execution.adbc.executor as adbc_module
from tests._adbc_execution_doubles import DummyDbapi
from tests._adbc_execution_doubles import FakeOptional

# ============================================================================
# Tests
# ============================================================================


def test_load_adbc_dbapi_requires_dbapi_attr(monkeypatch: pytest.MonkeyPatch) -> None:
    class DummyManager:
        pass

    monkeypatch.setattr(adbc_module, "_ADBC_DRIVER_MANAGER", FakeOptional(True, DummyManager()))

    with pytest.raises(AttributeError):
        adbc_module.load_adbc_dbapi()


def test_load_adbc_dbapi_success(monkeypatch: pytest.MonkeyPatch) -> None:
    class DummyManager:
        dbapi = object()

    monkeypatch.setattr(adbc_module, "_ADBC_DRIVER_MANAGER", FakeOptional(True, DummyManager()))

    assert adbc_module.load_adbc_dbapi() is DummyManager.dbapi


def test_load_adbc_postgres_dbapi_success(monkeypatch: pytest.MonkeyPatch) -> None:
    class DummyDriver:
        dbapi = object()

    monkeypatch.setattr(adbc_module, "_ADBC_POSTGRES", FakeOptional(True, DummyDriver()))

    assert adbc_module.load_adbc_postgres_dbapi() is DummyDriver.dbapi


def test_load_adbc_sqlite_dbapi_success(monkeypatch: pytest.MonkeyPatch) -> None:
    class DummyDriver:
        dbapi = object()

    monkeypatch.setattr(adbc_module, "_ADBC_SQLITE", FakeOptional(True, DummyDriver()))

    assert adbc_module.load_adbc_sqlite_dbapi() is DummyDriver.dbapi


def test_connect_adbc_requires_driver_for_manager() -> None:
    dbapi = DummyDbapi()
    dbapi.__name__ = "adbc_driver_manager.dbapi"

    with pytest.raises(ValueError):
        adbc_module.connect_adbc(uri="file:///tmp", dbapi=dbapi)


def test_connect_adbc_with_driver_uses_manager_kwargs() -> None:
    dbapi = DummyDbapi()
    dbapi.__name__ = "adbc_driver_manager.dbapi"

    result = adbc_module.connect_adbc(
        driver="sqlite",
        uri="file:///tmp",
        db_kwargs={"x": 1},
        conn_kwargs={"y": 2},
        dbapi=dbapi,
        autocommit=True,
    )

    assert result is not None
    assert dbapi.calls
    args, kwargs = dbapi.calls[0]
    assert args == ()
    assert kwargs["driver"] == "sqlite"
    assert kwargs["uri"] == "file:///tmp"
    assert kwargs["db_kwargs"]["x"] == 1
    assert kwargs["conn_kwargs"]["y"] == 2
    assert kwargs["autocommit"] is True


def test_connect_adbc_with_driver_specific_dbapi_uri() -> None:
    dbapi = DummyDbapi()
    dbapi.__name__ = "adbc_driver_sqlite.dbapi"

    adbc_module.connect_adbc(uri="file:///tmp", dbapi=dbapi)

    args, kwargs = dbapi.calls[0]
    assert args == ("file:///tmp",)
    assert kwargs == {}


def test_connect_adbc_with_driver_specific_dbapi_no_uri() -> None:
    dbapi = DummyDbapi()
    dbapi.__name__ = "adbc_driver_sqlite.dbapi"

    adbc_module.connect_adbc(dbapi=dbapi)

    args, kwargs = dbapi.calls[0]
    assert args == ()
    assert kwargs == {}


def test_connect_adbc_with_driver_specific_dbapi_forwards_options() -> None:
    dbapi = DummyDbapi()
    dbapi.__name__ = "adbc_driver_sqlite.dbapi"

    adbc_module.connect_adbc(
        uri="file:///tmp",
        db_kwargs={"x": 1},
        conn_kwargs={"y": 2},
        dbapi=dbapi,
        autocommit=True,
    )

    args, kwargs = dbapi.calls[0]
    assert args == ("file:///tmp",)
    assert kwargs == {"db_kwargs": {"x": 1}, "conn_kwargs": {"y": 2}, "autocommit": True}
