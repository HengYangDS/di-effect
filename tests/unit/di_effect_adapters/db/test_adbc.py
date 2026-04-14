"""Tests for ADBC helpers."""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Mapping
from typing import Optional

import pytest

import di_effect_adapters.db.adbc as adbc_module
from di_effect_adapters.db.sql_builder import build_select_literal_sql

# ============================================================================
# Helpers
# ============================================================================


class FakeOptional:
    def __init__(self, available: bool, module: Optional[object] = None) -> None:
        self.available = available
        self._module = module

    def require(self, _feature: str = '') -> object:
        if not self.available:
            raise RuntimeError('missing dependency')
        return self._module


class DummyCursor:
    def __init__(self) -> None:
        self.calls = []
        self.rowcount = 3

    def execute(self, sql: str, params: Optional[Mapping[str, object]] = None) -> None:
        self.calls.append((sql, params))

    def fetch_arrow_table(self) -> object:
        return {'arrow': True}

    def fetchall(self) -> object:
        return [('row', 1)]

    def close(self) -> None:
        self.calls.append(('close', None))


class DummyConnection:
    def __init__(self, cursor: Any) -> None:
        self._cursor = cursor

    def cursor(self) -> Any:
        return self._cursor


class DummyDbapi:
    def __init__(self) -> None:
        self.calls = []

    def connect(self, *args: Any, **kwargs: Any) -> object:
        self.calls.append((args, kwargs))
        return object()


# ============================================================================
# Tests
# ============================================================================


def test_load_adbc_dbapi_requires_dbapi_attr(monkeypatch):
    class DummyManager:
        pass

    monkeypatch.setattr(adbc_module, '_ADBC_DRIVER_MANAGER', FakeOptional(True, DummyManager()))
    with pytest.raises(AttributeError):
        adbc_module.load_adbc_dbapi()


def test_load_adbc_dbapi_success(monkeypatch):
    class DummyManager:
        dbapi = object()

    monkeypatch.setattr(adbc_module, '_ADBC_DRIVER_MANAGER', FakeOptional(True, DummyManager()))
    assert adbc_module.load_adbc_dbapi() is DummyManager.dbapi


def test_load_adbc_postgres_dbapi_success(monkeypatch):
    class DummyDriver:
        dbapi = object()

    monkeypatch.setattr(adbc_module, '_ADBC_POSTGRES', FakeOptional(True, DummyDriver()))
    assert adbc_module.load_adbc_postgres_dbapi() is DummyDriver.dbapi


def test_load_adbc_sqlite_dbapi_success(monkeypatch):
    class DummyDriver:
        dbapi = object()

    monkeypatch.setattr(adbc_module, '_ADBC_SQLITE', FakeOptional(True, DummyDriver()))
    assert adbc_module.load_adbc_sqlite_dbapi() is DummyDriver.dbapi


def test_connect_adbc_requires_driver_for_manager():
    dbapi = DummyDbapi()
    dbapi.__name__ = 'adbc_driver_manager.dbapi'
    with pytest.raises(ValueError):
        adbc_module.connect_adbc(uri='file:///tmp', dbapi=dbapi)


def test_connect_adbc_with_driver_uses_manager_kwargs():
    dbapi = DummyDbapi()
    dbapi.__name__ = 'adbc_driver_manager.dbapi'
    result = adbc_module.connect_adbc(
        driver='sqlite',
        uri='file:///tmp',
        db_kwargs={'x': 1},
        conn_kwargs={'y': 2},
        dbapi=dbapi,
        autocommit=True,
    )
    assert result is not None
    assert dbapi.calls
    args, kwargs = dbapi.calls[0]
    assert args == ()
    assert kwargs['driver'] == 'sqlite'
    assert kwargs['uri'] == 'file:///tmp'
    assert kwargs['db_kwargs']['x'] == 1
    assert kwargs['conn_kwargs']['y'] == 2
    assert kwargs['autocommit'] is True


def test_connect_adbc_with_driver_specific_dbapi_uri():
    dbapi = DummyDbapi()
    dbapi.__name__ = 'adbc_driver_sqlite.dbapi'
    adbc_module.connect_adbc(uri='file:///tmp', dbapi=dbapi)
    args, kwargs = dbapi.calls[0]
    assert args == ('file:///tmp',)
    assert kwargs == {}


def test_connect_adbc_with_driver_specific_dbapi_no_uri():
    dbapi = DummyDbapi()
    dbapi.__name__ = 'adbc_driver_sqlite.dbapi'
    adbc_module.connect_adbc(dbapi=dbapi)
    args, kwargs = dbapi.calls[0]
    assert args == ()
    assert kwargs == {}


def test_adbc_executor_execute_sql_closes_cursor():
    cursor = DummyCursor()
    executor = adbc_module.AdbcExecutor(connection=DummyConnection(cursor))
    select_sql = build_select_literal_sql('1')
    result = executor.execute_sql(select_sql, {'a': 1})
    assert result == 3
    assert cursor.calls[0] == (select_sql, {'a': 1})
    assert cursor.calls[-1][0] == 'close'


def test_adbc_executor_fetch_sql_prefers_arrow():
    cursor = DummyCursor()
    executor = adbc_module.AdbcExecutor(connection=DummyConnection(cursor))
    result = executor.fetch_sql(build_select_literal_sql('1'))
    assert result == {'arrow': True}


def test_adbc_executor_fetch_sql_fallbacks_to_fetchall():
    cursor = DummyCursor()
    cursor.fetch_arrow_table = None
    executor = adbc_module.AdbcExecutor(connection=DummyConnection(cursor))
    result = executor.fetch_sql(build_select_literal_sql('1'))
    assert result == [('row', 1)]


def test_adbc_executor_fetch_sql_requires_fetcher():
    cursor = DummyCursor()
    cursor.fetch_arrow_table = None
    cursor.fetchall = None
    executor = adbc_module.AdbcExecutor(connection=DummyConnection(cursor))
    with pytest.raises(AttributeError):
        executor.fetch_sql(build_select_literal_sql('1'))


def test_adbc_executor_executes_sql_files(tmp_path):
    sql_path = tmp_path / 'query.sql'
    select_sql = build_select_literal_sql('1')
    sql_path.write_text(select_sql, encoding='utf-8')

    cursor = DummyCursor()
    executor = adbc_module.AdbcExecutor(connection=DummyConnection(cursor))
    result = executor.execute_path(str(sql_path), {'a': 1})
    assert result == 3
    assert cursor.calls[0] == (select_sql, {'a': 1})


def test_create_adbc_executor_returns_wrapper():
    connection = object()
    executor = adbc_module.create_adbc_executor(connection)
    assert executor.connection is connection
