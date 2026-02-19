"""RDBMS connector helpers.

Responsibility: Adapt RDBMS connector helpers.
Usage: Use to bridge external systems into di-effect.
Boundary: No orchestration or lifecycle management beyond the adapter surface.
"""

# ============================================================================
# Imports
# ============================================================================

import sqlite3
import tempfile
from pathlib import Path
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import cast

from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_dataeng.io_connectors.base import _coerce_row_payload
from di_effect_dataeng.io_connectors.base import _normalize_rows
from di_effect_dataeng.io_connectors.base import _resolve_params
from di_effect_dataeng.io_connectors.base import _sqlite_type
from di_effect_db.sql import SQL_MODE_EXECUTE
from di_effect_db.sql import SqlExecutor
from di_effect_db.sql import build_sql_params
from di_effect_db.sql import read_sql_file
from di_effect_db.sql import resolve_sql_mode
from di_effect_db.sql import run_sql_step
from di_effect_db.sqlalchemy.engine import create_sqlalchemy_engine
from di_effect_db.sqlalchemy.executor import create_sqlalchemy_executor

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'read_rdbms_source',
    'write_rdbms_sink',
]

# ============================================================================
# Public API
# ============================================================================


def read_rdbms_source(
    metadata: Mapping[str, object],
    *,
    executor: Optional[object] = None,
    sqlalchemy_module: Optional[object] = None,
) -> object:
    """Read rows from an RDBMS source using SQLAlchemy or sqlite fallback."""
    params = _resolve_params(metadata, 'source.params')
    sql_path = metadata.get('sql.path')
    table = metadata.get('source.table')
    if not sql_path and not table:
        raise ValueError('source.table or sql.path is required for rdbms source')

    sql_mode = resolve_sql_mode(metadata)
    sql_params = build_sql_params(metadata)

    active_executor = executor
    if active_executor is None:
        url = metadata.get('source.uri') or params.get('url')
        if url:
            engine_kwargs = params.get('engine_kwargs', {})
            if engine_kwargs and not isinstance(engine_kwargs, Mapping):
                raise TypeError('source.params.engine_kwargs must be a mapping')
            engine_kwargs_map = cast(Mapping[str, object], engine_kwargs)
            engine = create_sqlalchemy_engine(
                normalize_non_empty_str(url, field='source.uri'),
                module=sqlalchemy_module,
                **dict(engine_kwargs_map or {}),
            )
            active_executor = create_sqlalchemy_executor(engine, module=sqlalchemy_module)

    if active_executor is None:
        database = params.get('database') or metadata.get('source.path')
        return _read_sqlite_rows(
            str(database) if database else '',
            table=str(table) if table else None,
            sql_path=str(sql_path) if sql_path else None,
            params=sql_params,
            mode=sql_mode,
        )

    if sql_path:
        executor_obj = cast(SqlExecutor, active_executor)
        return _normalize_rows(
            run_sql_step(executor_obj, path=str(sql_path), params=sql_params, mode=sql_mode)
        )

    if hasattr(active_executor, 'fetch_sql') and sql_mode != SQL_MODE_EXECUTE:
        fetch_sql = active_executor.fetch_sql
        result = fetch_sql('SELECT * FROM "{}"'.format(table), sql_params)
        return _normalize_rows(result)

    if hasattr(active_executor, 'execute_sql'):
        execute_sql = active_executor.execute_sql
        return execute_sql('SELECT * FROM "{}"'.format(table), sql_params)

    temp_sql = 'SELECT * FROM "{}"'.format(table)
    with tempfile.NamedTemporaryFile(delete=False, suffix='.sql') as temp_handle:
        temp_handle.write(temp_sql.encode('utf-8'))
        temp_path = Path(temp_handle.name)
    try:
        executor_obj = cast(SqlExecutor, active_executor)
        return _normalize_rows(
            run_sql_step(executor_obj, path=str(temp_path), params=sql_params, mode=sql_mode)
        )
    finally:
        if temp_path.exists():
            temp_path.unlink()


def write_rdbms_sink(
    metadata: Mapping[str, object],
    rows: object,
    *,
    executor: Optional[object] = None,
    sqlalchemy_module: Optional[object] = None,
) -> object:
    """Write rows to an RDBMS sink using SQLAlchemy or sqlite fallback."""
    sink_table = metadata.get('sink.table')
    if sink_table is None:
        raise ValueError('sink.table is required for rdbms sink')
    table = normalize_non_empty_str(str(sink_table), field='sink.table')
    mode = str(metadata.get('sink.mode') or 'append').lower()
    row_list, row_count = _coerce_row_payload(rows)

    active_executor = executor
    if active_executor is None:
        params = _resolve_params(metadata, 'sink.params')
        url = metadata.get('sink.uri') or params.get('url')
        if url:
            engine_kwargs = params.get('engine_kwargs', {})
            if engine_kwargs and not isinstance(engine_kwargs, Mapping):
                raise TypeError('sink.params.engine_kwargs must be a mapping')
            engine_kwargs_map = cast(Mapping[str, object], engine_kwargs)
            engine = create_sqlalchemy_engine(
                normalize_non_empty_str(url, field='sink.uri'),
                module=sqlalchemy_module,
                **dict(engine_kwargs_map or {}),
            )
            active_executor = create_sqlalchemy_executor(engine, module=sqlalchemy_module)

    if active_executor is None:
        params = _resolve_params(metadata, 'sink.params')
        database = (
            metadata.get('sink.database') or metadata.get('sink.path') or params.get('database')
        )
        return _write_sqlite_rows(
            str(database) if database else '',
            table=table,
            rows=row_list,
            mode=mode,
        )

    if mode == 'overwrite' and hasattr(active_executor, 'execute_sql'):
        execute_sql = active_executor.execute_sql
        execute_sql(f'DELETE FROM "{table}"')

    if hasattr(active_executor, 'execute_sql'):
        execute_sql = active_executor.execute_sql
        columns = list(row_list[0].keys()) if row_list else []
        if not columns:
            return 0
        insert_cols = ', '.join(f'"{column}"' for column in columns)
        placeholders = ', '.join(f':{column}' for column in columns)
        sql = f'INSERT INTO "{table}" ({insert_cols}) VALUES ({placeholders})'
        for row in row_list:
            execute_sql(sql, row)
        return row_count or 0

    raise AttributeError('rdbms executor does not support execute_sql')


# ============================================================================
# Private Helpers
# ============================================================================


def _read_sqlite_rows(
    database: str,
    *,
    table: Optional[str],
    sql_path: Optional[str],
    params: Mapping[str, object],
    mode: str,
) -> object:
    """Internal helper for read sqlite rows."""
    if not database:
        raise ValueError('source.params.database is required for sqlite fallback')
    conn = sqlite3.connect(database)
    cursor = None
    try:
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        if sql_path:
            sql_text = read_sql_file(sql_path)
            cursor.execute(sql_text, dict(params))
        else:
            table_name = normalize_non_empty_str(table, field='source.table')
            cursor.execute('SELECT * FROM "{}"'.format(table_name))
        if mode == SQL_MODE_EXECUTE:
            conn.commit()
            return cursor.rowcount
        return [dict(row) for row in cursor.fetchall()]
    finally:
        if cursor is not None:
            cursor.close()
        conn.close()


def _write_sqlite_rows(
    database: str,
    *,
    table: str,
    rows: Sequence[Mapping[str, object]],
    mode: str,
) -> int:
    """Internal helper for write sqlite rows."""
    if not database:
        raise ValueError('sink.database is required for sqlite fallback')
    if not rows:
        return 0
    columns = list(rows[0].keys())
    column_defs = ', '.join(
        '"{0}" {1}'.format(column, _sqlite_type(rows[0][column])) for column in columns
    )
    insert_cols = ', '.join(f'"{column}"' for column in columns)
    placeholders = ', '.join('?' for _ in columns)
    conn = sqlite3.connect(database)
    cursor = None
    try:
        cursor = conn.cursor()
        if mode == 'overwrite':
            cursor.execute(f'DROP TABLE IF EXISTS "{table}"')
        cursor.execute(f'CREATE TABLE IF NOT EXISTS "{table}" ({column_defs})')
        values = [[row.get(column) for column in columns] for row in rows]
        cursor.executemany(
            f'INSERT INTO "{table}" ({insert_cols}) VALUES ({placeholders})',
            values,
        )
        conn.commit()
    finally:
        if cursor is not None:
            cursor.close()
        conn.close()
    return len(rows)
