"""DuckDB connector helpers.

Responsibility: Read and write DuckDB sources and sinks.
Usage: Use when metadata targets DuckDB.
Boundary: No client lifecycle management.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from typing import Mapping
from typing import Optional
from typing import Sequence

from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.optional import require_callable
from di_effect_data.metadata_keys import RESOURCE_TYPE
from di_effect_data.metadata_keys import RESOURCE_URI
from di_effect_data.dataeng.io_connectors.base import _coerce_row_payload
from di_effect_data.dataeng.io_connectors.base import _resolve_params
from di_effect_data.dataeng.io_connectors.base import _sqlite_type
from di_effect_adapters.db.duckdb import create_duckdb_connection
from di_effect_adapters.db.sql import SQL_MODE_EXECUTE
from di_effect_adapters.db.sql import build_sql_params
from di_effect_adapters.db.sql import read_sql_file
from di_effect_adapters.db.sql import resolve_sql_mode
from di_effect_adapters.db.sql_builder import build_create_table_sql
from di_effect_adapters.db.sql_builder import build_drop_table_sql
from di_effect_adapters.db.sql_builder import build_insert_sql
from di_effect_adapters.db.sql_builder import build_select_sql

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'read_duckdb_source',
    'write_duckdb_sink',
]

# ============================================================================
# Types and Constants
# ============================================================================

_IDENTIFIER_RE = re.compile(r'^[A-Za-z_][A-Za-z0-9_]*$')

# ============================================================================
# Public API
# ============================================================================


def read_duckdb_source(
    metadata: Mapping[str, object],
    *,
    module: Optional[object] = None,
    connection_factory: Optional[object] = None,
) -> object:
    """Read rows from a DuckDB source.

    Args:
        metadata (Mapping[str, object]): Metadata mapping.
        module (Optional[object]): Input module.
        connection_factory (Optional[object]): Input connection factory.

    Returns:
        object: Computed result.

    Raises:
        ValueError: Raised when the operation fails.
    """
    params = _resolve_params(metadata, 'source.params')
    resource_uri = metadata.get(RESOURCE_URI)
    sql_path = str(resource_uri) if resource_uri else None
    table = metadata.get('source.table')
    if not sql_path and not table:
        message = 'source.table or {0} is required for duckdb source'.format(RESOURCE_URI)
        raise ValueError(message)
    resource_type = metadata.get(RESOURCE_TYPE)
    if resource_type is not None and str(resource_type) != 'sql':
        raise ValueError('resource.type must be sql for duckdb source')

    sql_mode = resolve_sql_mode(metadata)
    sql_params = build_sql_params(metadata)
    database = params.get('database') or metadata.get('source.path')
    return _read_duckdb_rows(
        str(database) if database else '',
        table=str(table) if table else None,
        sql_path=str(sql_path) if sql_path else None,
        params=sql_params,
        mode=sql_mode,
        module=module,
        connection_factory=connection_factory,
    )


def write_duckdb_sink(
    metadata: Mapping[str, object],
    rows: object,
    *,
    module: Optional[object] = None,
    connection_factory: Optional[object] = None,
) -> object:
    """Write rows to a DuckDB sink.

    Args:
        metadata (Mapping[str, object]): Metadata mapping.
        rows (object): Input rows.
        module (Optional[object]): Input module.
        connection_factory (Optional[object]): Input connection factory.

    Returns:
        object: Computed result.

    Raises:
        ValueError: Raised when the operation fails.
    """
    sink_table = metadata.get('sink.table')
    if sink_table is None:
        raise ValueError('sink.table is required for duckdb sink')
    table = _normalize_identifier(str(sink_table), field='sink.table')
    mode = str(metadata.get('sink.mode') or 'append').lower()
    row_list, _ = _coerce_row_payload(rows)
    params = _resolve_params(metadata, 'sink.params')
    database = metadata.get('sink.database') or metadata.get('sink.path') or params.get('database')
    return _write_duckdb_rows(
        str(database) if database else '',
        table=table,
        rows=row_list,
        mode=mode,
        module=module,
        connection_factory=connection_factory,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _read_duckdb_rows(
    database: str,
    *,
    table: Optional[str],
    sql_path: Optional[str],
    params: Mapping[str, object],
    mode: str,
    module: Optional[object],
    connection_factory: Optional[object],
) -> object:
    """Read duckdb rows.

    Args:
        database (str): Input database.
        table (Optional[str]): Input table.
        sql_path (Optional[str]): Input sql path.
        params (Mapping[str, object]): Input params.
        mode (str): Input mode.
        module (Optional[object]): Input module.
        connection_factory (Optional[object]): Input connection factory.

    Returns:
        object: Computed result.

    Raises:
        ValueError: Raised when the operation fails.
    """
    if not database:
        raise ValueError('source.params.database is required for duckdb source')
    factory = connection_factory or create_duckdb_connection
    factory = require_callable(factory, message='duckdb connection factory is not callable')
    conn = factory(database, module=module)
    try:
        if sql_path:
            sql_text = read_sql_file(sql_path)
            cursor = conn.execute(sql_text, dict(params))
        else:
            if table is None:
                raise ValueError('source.table is required for duckdb source')
            table_name = _normalize_identifier(table, field='source.table')
            cursor = conn.execute(
                build_select_sql(
                    table_name,
                    ['*'],
                    quote_identifiers=True,
                )
            )
        if mode == SQL_MODE_EXECUTE:
            committer = getattr(conn, 'commit', None)
            if callable(committer):
                committer()
            rowcount = getattr(cursor, 'rowcount', None)
            return rowcount if isinstance(rowcount, int) else 0
        rows = cursor.fetchall()
        columns = [desc[0] for desc in cursor.description] if cursor.description else []
        return [dict(zip(columns, row)) for row in rows]
    finally:
        closer = getattr(conn, 'close', None)
        if callable(closer):
            closer()


def _write_duckdb_rows(
    database: str,
    *,
    table: str,
    rows: Sequence[Mapping[str, object]],
    mode: str,
    module: Optional[object],
    connection_factory: Optional[object],
) -> int:
    """Write duckdb rows.

    Args:
        database (str): Input database.
        table (str): Input table.
        rows (Sequence[Mapping[str, object]]): Input rows.
        mode (str): Input mode.
        module (Optional[object]): Input module.
        connection_factory (Optional[object]): Input connection factory.

    Returns:
        int: Computed result.

    Raises:
        ValueError: Raised when the operation fails.
    """
    if not database:
        raise ValueError('sink.database is required for duckdb sink')
    if not rows:
        return 0
    columns = [str(column) for column in rows[0]]
    for column in columns:
        _normalize_identifier(column, field='sink.columns')
    column_defs = [(column, _sqlite_type(rows[0][column])) for column in columns]
    insert_sql = build_insert_sql(
        table,
        columns,
        placeholder_style='qmark',
        quote_identifiers=True,
    )
    factory = connection_factory or create_duckdb_connection
    factory = require_callable(factory, message='duckdb connection factory is not callable')
    conn = factory(database, module=module)
    try:
        if mode == 'overwrite':
            conn.execute(
                build_drop_table_sql(
                    table,
                    if_exists=True,
                    quote_identifiers=True,
                )
            )
        conn.execute(
            build_create_table_sql(
                table,
                column_defs,
                if_not_exists=True,
                quote_identifiers=True,
            )
        )
        values = [[row.get(column) for column in columns] for row in rows]
        executemany = getattr(conn, 'executemany', None)
        if callable(executemany):
            executemany(insert_sql, values)
        else:
            for row in values:
                conn.execute(insert_sql, row)
    finally:
        closer = getattr(conn, 'close', None)
        if callable(closer):
            closer()
    return len(rows)


def _normalize_identifier(value: str, *, field: str) -> str:
    """Normalize SQL identifier (table/column name).

    Args:
        value (str): Raw identifier value.
        field (str): Metadata field name for error reporting.

    Returns:
        str: Normalized identifier.

    Raises:
        ValueError: If the identifier is invalid.
    """
    normalized = normalize_non_empty_str(value, field=field)
    if not _IDENTIFIER_RE.match(normalized):
        raise ValueError(f'{field} must be a valid SQL identifier')
    return normalized
