"""Tests for SQL helpers and executors."""

# ============================================================================
# Imports
# ============================================================================

from datetime import date
from datetime import datetime

import pytest

from di_effect_adapters.db.sql import build_sql_params
from di_effect_adapters.db.sql import read_sql_file
from di_effect_adapters.db.sql import resolve_sql_mode
from di_effect_adapters.db.sql import run_sql_step
from di_effect_adapters.db.sql_builder import build_select_literal_sql
from di_effect_adapters.db.sql_keys import SQL_MODE
from di_effect_adapters.db.sql_keys import SQL_PARAMS
from di_effect_adapters.db.sqlalchemy.executor import SqlAlchemyExecutor

# ============================================================================
# Tests
# ============================================================================


def test_read_sql_file_reads_contents(tmp_path):
    path = tmp_path / 'query.sql'
    select_sql = build_select_literal_sql('1')
    path.write_text(select_sql, encoding='utf-8')
    assert read_sql_file(str(path)) == select_sql


def test_resolve_sql_mode_defaults_to_fetch():
    assert resolve_sql_mode() == 'fetch'


def test_resolve_sql_mode_from_metadata():
    assert resolve_sql_mode({SQL_MODE: 'Execute'}) == 'execute'


def test_resolve_sql_mode_override():
    assert resolve_sql_mode({SQL_MODE: 'fetch'}, mode='execute') == 'execute'


def test_resolve_sql_mode_rejects_invalid():
    with pytest.raises(ValueError):
        resolve_sql_mode({SQL_MODE: 'invalid'})


def test_build_sql_params_merges_runtime_ds():
    runtime_ctx = {'schedule_time': datetime(2026, 2, 1, 9, 0, 0)}
    params = build_sql_params({SQL_PARAMS: {'foo': 1}}, runtime_ctx)
    assert params == {'foo': 1, 'ds': '2026-02-01'}


def test_build_sql_params_accepts_date():
    runtime_ctx = {'schedule_time': date(2026, 2, 4)}
    params = build_sql_params({}, runtime_ctx)
    assert params == {'ds': '2026-02-04'}


def test_build_sql_params_ignores_none_schedule_time():
    params = build_sql_params({}, {'schedule_time': None})
    assert params == {}


def test_build_sql_params_uses_string_schedule_time():
    runtime_ctx = {'schedule_time': '2026-02-02T00:00:00Z'}
    params = build_sql_params({}, runtime_ctx)
    assert params == {'ds': '2026-02-02'}


def test_build_sql_params_keeps_existing_ds():
    runtime_ctx = {'schedule_time': datetime(2026, 2, 3, 0, 0, 0)}
    params = build_sql_params({SQL_PARAMS: {'ds': '2026-01-01'}}, runtime_ctx)
    assert params == {'ds': '2026-01-01'}


def test_build_sql_params_ignores_empty_schedule_time():
    params = build_sql_params({}, {'schedule_time': ''})
    assert params == {}


def test_build_sql_params_rejects_non_mapping():
    with pytest.raises(TypeError):
        build_sql_params({SQL_PARAMS: ['bad']})


def test_run_sql_step_execute_path():
    calls = []

    class FakeExecutor:
        def execute_path(self, path, params):
            calls.append(('execute', path, params))
            return 'ok'

        def fetch_path(self, path, params):
            calls.append(('fetch', path, params))
            return 'rows'

    result = run_sql_step(
        FakeExecutor(), path='query.sql', params={'ds': '2026-02-01'}, mode='execute'
    )
    assert result == 'ok'
    assert calls == [('execute', 'query.sql', {'ds': '2026-02-01'})]


def test_run_sql_step_fetch_path():
    calls = []

    class FakeExecutor:
        def execute_path(self, path, params):
            calls.append(('execute', path, params))
            return 'ok'

        def fetch_path(self, path, params):
            calls.append(('fetch', path, params))
            return 'rows'

    result = run_sql_step(FakeExecutor(), path='query.sql', params={}, mode='fetch')
    assert result == 'rows'
    assert calls == [('fetch', 'query.sql', {})]


def test_run_sql_step_resolves_file_uri(tmp_path):
    calls = []

    class FakeExecutor:
        def execute_path(self, path, params):
            calls.append(('execute', path, params))
            return 'ok'

        def fetch_path(self, path, params):
            calls.append(('fetch', path, params))
            return 'rows'

    sql_path = tmp_path / 'query.sql'
    sql_path.write_text('select 1', encoding='utf-8')
    result = run_sql_step(FakeExecutor(), path=sql_path.as_uri(), params={}, mode='fetch')
    assert result == 'rows'
    assert calls == [('fetch', str(sql_path), {})]


def test_run_sql_step_rejects_invalid_mode():
    with pytest.raises(ValueError):
        run_sql_step(object(), path='query.sql', params={}, mode='bad')


def test_sqlalchemy_executor_execute_path_uses_engine(tmp_path):
    calls = []

    class FakeResult:
        rowcount = 7

        def fetchall(self):
            return [('ok',)]

    class ConnectionContext:
        def __init__(self, conn):
            self._conn = conn

        def __enter__(self):
            return self._conn

        def __exit__(self, exc_type, exc, traceback):
            return False

    class FakeConnection:
        def execute(self, statement, params):
            calls.append((statement, params))
            return FakeResult()

    class FakeEngine:
        def begin(self):
            return ConnectionContext(FakeConnection())

        def connect(self):
            return ConnectionContext(FakeConnection())

    class FakeSqlAlchemy:
        @staticmethod
        def text(sql):
            return f'text:{sql}'

    engine = FakeEngine()
    executor = SqlAlchemyExecutor(engine=engine, module=FakeSqlAlchemy)

    sql_path = tmp_path / 'query.sql'
    select_sql = build_select_literal_sql('1')
    sql_path.write_text(select_sql, encoding='utf-8')
    result = executor.execute_path(str(sql_path), {})
    assert result == 7
    assert calls == [('text:{0}'.format(select_sql), {})]


def test_sqlalchemy_executor_fetch_path_uses_engine(tmp_path):
    calls = []

    class FakeResult:
        def fetchall(self):
            return [('row', 1)]

    class ConnectionContext:
        def __init__(self, conn):
            self._conn = conn

        def __enter__(self):
            return self._conn

        def __exit__(self, exc_type, exc, traceback):
            return False

    class FakeConnection:
        def execute(self, statement, params):
            calls.append((statement, params))
            return FakeResult()

    class FakeEngine:
        def begin(self):
            return ConnectionContext(FakeConnection())

        def connect(self):
            return ConnectionContext(FakeConnection())

    class FakeSqlAlchemy:
        @staticmethod
        def text(sql):
            return f'text:{sql}'

    engine = FakeEngine()
    executor = SqlAlchemyExecutor(engine=engine, module=FakeSqlAlchemy)

    sql_path = tmp_path / 'fetch.sql'
    select_sql = build_select_literal_sql('1')
    sql_path.write_text(select_sql, encoding='utf-8')
    rows = executor.fetch_path(str(sql_path), {'ds': '2026-02-01'})
    assert rows == [('row', 1)]
    assert calls == [('text:{0}'.format(select_sql), {'ds': '2026-02-01'})]
