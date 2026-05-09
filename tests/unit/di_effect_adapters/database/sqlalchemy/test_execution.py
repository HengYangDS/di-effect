"""Tests for SQLAlchemy execution surface."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

from di_effect_adapters.database.sql.builders.statements import build_select_literal_sql
from di_effect_adapters.database.sqlalchemy.execution import SqlAlchemyExecutor
from di_effect_adapters.database.sqlalchemy.execution import create_sqlalchemy_executor

# ============================================================================
# Tests
# ============================================================================


def test_sqlalchemy_executor_requires_text() -> None:
    class FakeEngine:
        def begin(self) -> None:
            return None

    class FakeSqlAlchemy:
        text = None

    executor = SqlAlchemyExecutor(engine=FakeEngine(), module=FakeSqlAlchemy)

    with pytest.raises(AttributeError):
        executor.execute_sql(build_select_literal_sql('1'))


def test_sqlalchemy_executor_rejects_bad_params() -> None:
    class FakeEngine:
        def begin(self) -> None:
            return None

    class FakeSqlAlchemy:
        @staticmethod
        def text(sql: object) -> object:
            return sql

    executor = SqlAlchemyExecutor(engine=FakeEngine(), module=FakeSqlAlchemy)

    with pytest.raises(TypeError):
        executor.execute_sql(build_select_literal_sql('1'), params=['bad'])


def test_sqlalchemy_executor_fetch_sql_uses_all() -> None:
    calls = []

    class FakeResult:
        def all(self) -> object:
            return [('row', 1)]

    class ConnectionContext:
        def __init__(self, connection: object) -> None:
            self._connection = connection

        def __enter__(self) -> object:
            return self._connection

        def __exit__(self, exc_type: object, exc: object, traceback: object) -> object:
            return False

    class FakeConnection:
        def execute(self, statement: object, params: object) -> object:
            calls.append((statement, params))
            return FakeResult()

    class FakeEngine:
        def connect(self) -> object:
            return ConnectionContext(FakeConnection())

    class FakeSqlAlchemy:
        @staticmethod
        def text(sql: object) -> str:
            return f'text:{sql}'

    executor = SqlAlchemyExecutor(engine=FakeEngine(), module=FakeSqlAlchemy)
    select_sql = build_select_literal_sql('1')
    rows = executor.fetch_sql(select_sql, {'x': 1})

    assert rows == [('row', 1)]
    assert calls == [(f'text:{select_sql}', {'x': 1})]


def test_sqlalchemy_executor_fetch_sql_requires_fetch() -> None:
    class FakeResult:
        pass

    class ConnectionContext:
        def __init__(self, connection: object) -> None:
            self._connection = connection

        def __enter__(self) -> object:
            return self._connection

        def __exit__(self, exc_type: object, exc: object, traceback: object) -> object:
            return False

    class FakeConnection:
        def execute(self, statement: object, params: object) -> object:
            return FakeResult()

    class FakeEngine:
        def connect(self) -> object:
            return ConnectionContext(FakeConnection())

    class FakeSqlAlchemy:
        @staticmethod
        def text(sql: object) -> object:
            return sql

    executor = SqlAlchemyExecutor(engine=FakeEngine(), module=FakeSqlAlchemy)

    with pytest.raises(AttributeError):
        executor.fetch_sql(build_select_literal_sql('1'))


def test_create_sqlalchemy_executor_helper() -> None:
    executor = create_sqlalchemy_executor('engine')

    assert isinstance(executor, SqlAlchemyExecutor)


def test_sqlalchemy_executor_execute_path_uses_engine(tmp_path: Path) -> None:
    calls = []

    class FakeResult:
        rowcount = 7

        def fetchall(self) -> object:
            return [('ok',)]

    class ConnectionContext:
        def __init__(self, connection: object) -> None:
            self._connection = connection

        def __enter__(self) -> object:
            return self._connection

        def __exit__(self, exc_type: object, exc: object, traceback: object) -> object:
            return False

    class FakeConnection:
        def execute(self, statement: object, params: object) -> object:
            calls.append((statement, params))
            return FakeResult()

    class FakeEngine:
        def begin(self) -> object:
            return ConnectionContext(FakeConnection())

        def connect(self) -> object:
            return ConnectionContext(FakeConnection())

    class FakeSqlAlchemy:
        @staticmethod
        def text(sql: object) -> str:
            return f'text:{sql}'

    executor = SqlAlchemyExecutor(engine=FakeEngine(), module=FakeSqlAlchemy)
    sql_path = tmp_path / 'query.sql'
    select_sql = build_select_literal_sql('1')
    sql_path.write_text(select_sql, encoding='utf-8')
    result = executor.execute_path(str(sql_path), {})

    assert result == 7
    assert calls == [(f'text:{select_sql}', {})]


def test_sqlalchemy_executor_fetch_path_uses_engine(tmp_path: Path) -> None:
    calls = []

    class FakeResult:
        def fetchall(self) -> object:
            return [('row', 1)]

    class ConnectionContext:
        def __init__(self, connection: object) -> None:
            self._connection = connection

        def __enter__(self) -> object:
            return self._connection

        def __exit__(self, exc_type: object, exc: object, traceback: object) -> object:
            return False

    class FakeConnection:
        def execute(self, statement: object, params: object) -> object:
            calls.append((statement, params))
            return FakeResult()

    class FakeEngine:
        def begin(self) -> object:
            return ConnectionContext(FakeConnection())

        def connect(self) -> object:
            return ConnectionContext(FakeConnection())

    class FakeSqlAlchemy:
        @staticmethod
        def text(sql: object) -> str:
            return f'text:{sql}'

    executor = SqlAlchemyExecutor(engine=FakeEngine(), module=FakeSqlAlchemy)
    sql_path = tmp_path / 'fetch.sql'
    select_sql = build_select_literal_sql('1')
    sql_path.write_text(select_sql, encoding='utf-8')
    rows = executor.fetch_path(str(sql_path), {'ds': '2026-02-01'})

    assert rows == [('row', 1)]
    assert calls == [(f'text:{select_sql}', {'ds': '2026-02-01'})]
