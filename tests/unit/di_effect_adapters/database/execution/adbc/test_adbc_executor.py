"""Tests for the ADBC executor."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_adapters.database.execution.adbc.executor as adbc_module
from di_effect_adapters.database.sql.builders.statements import build_select_literal_sql
from tests.unit.di_effect_adapters.database.execution.adbc.support import DummyConnection
from tests.unit.di_effect_adapters.database.execution.adbc.support import DummyCursor

# ============================================================================
# Tests
# ============================================================================


def test_adbc_executor_execute_sql_closes_cursor() -> None:
    cursor = DummyCursor()
    executor = adbc_module.AdbcExecutor(connection=DummyConnection(cursor))
    select_sql = build_select_literal_sql('1')
    result = executor.execute_sql(select_sql, {'a': 1})

    assert result == 3
    assert cursor.calls[0] == (select_sql, {'a': 1})
    assert cursor.calls[-1][0] == 'close'


def test_adbc_executor_fetch_sql_prefers_arrow() -> None:
    cursor = DummyCursor()
    executor = adbc_module.AdbcExecutor(connection=DummyConnection(cursor))

    assert executor.fetch_sql(build_select_literal_sql('1')) == {'arrow': True}


def test_adbc_executor_fetch_sql_fallbacks_to_fetchall() -> None:
    cursor = DummyCursor()
    cursor.fetch_arrow_table = None
    executor = adbc_module.AdbcExecutor(connection=DummyConnection(cursor))

    assert executor.fetch_sql(build_select_literal_sql('1')) == [('row', 1)]


def test_adbc_executor_fetch_sql_requires_fetcher() -> None:
    cursor = DummyCursor()
    cursor.fetch_arrow_table = None
    cursor.fetchall = None
    executor = adbc_module.AdbcExecutor(connection=DummyConnection(cursor))

    with pytest.raises(AttributeError):
        executor.fetch_sql(build_select_literal_sql('1'))


def test_adbc_executor_executes_sql_files(tmp_path: Path) -> None:
    sql_path = tmp_path / 'query.sql'
    select_sql = build_select_literal_sql('1')
    sql_path.write_text(select_sql, encoding='utf-8')

    cursor = DummyCursor()
    executor = adbc_module.AdbcExecutor(connection=DummyConnection(cursor))
    result = executor.execute_path(str(sql_path), {'a': 1})

    assert result == 3
    assert cursor.calls[0] == (select_sql, {'a': 1})


def test_create_adbc_executor_returns_wrapper() -> None:
    connection = object()
    executor = adbc_module.create_adbc_executor(connection)

    assert executor.connection is connection
