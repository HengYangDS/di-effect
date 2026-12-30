"""SQLite fallback helpers for RDBMS connectors.

Responsibility: Execute read and write operations against sqlite fallback databases.
Usage: Internal to `rdbms.source` and `rdbms.sink`.
Boundary: No SQLAlchemy executor resolution.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from collections.abc import Sequence

from di_effect_adapters.database.backends.sqlite import create_sqlite_connection
from di_effect_adapters.database.sql.builders.statements import build_create_table_sql
from di_effect_adapters.database.sql.builders.statements import build_drop_table_sql
from di_effect_adapters.database.sql.builders.statements import build_insert_sql
from di_effect_adapters.database.sql.builders.statements import build_select_sql
from di_effect_adapters.database.sql.execution.loading import read_sql_file
from di_effect_adapters.database.sql.execution.modes import SQL_MODE_EXECUTE
from di_effect_adapters.database.sql.syntax.identifiers import normalize_identifier
from di_effect_data.io.connectors.semantics import SINK_COLUMNS_KEY
from di_effect_data.io.connectors.semantics import SINK_DATABASE_KEY
from di_effect_data.io.connectors.semantics import SOURCE_PARAMS_KEY
from di_effect_data.io.connectors.semantics import SOURCE_TABLE_KEY
from di_effect_data.io.connectors.tabular.sqlite import sqlite_type

# ============================================================================
# Private Helpers
# ============================================================================


def _read_sqlite_rows(
    database: str,
    *,
    table: str | None,
    sql_path: str | None,
    params: Mapping[str, object],
    mode: str,
) -> object:
    """Read rows from one sqlite fallback database."""
    if not database:
        message = f"{SOURCE_PARAMS_KEY}.database is required for sqlite fallback"
        raise ValueError(message)
    conn = create_sqlite_connection(database)
    cursor = None
    try:
        cursor = conn.cursor()
        if sql_path:
            sql_text = read_sql_file(sql_path)
            cursor.execute(sql_text, dict(params))
        else:
            if table is None:
                message = f"{SOURCE_TABLE_KEY} is required for sqlite fallback"
                raise ValueError(message)
            table_name = normalize_identifier(table, field=SOURCE_TABLE_KEY)
            cursor.execute(
                build_select_sql(
                    table_name,
                    ["*"],
                    quote_identifiers=True,
                )
            )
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
    """Write rows into one sqlite fallback database."""
    if not database:
        message = f"{SINK_DATABASE_KEY} is required for sqlite fallback"
        raise ValueError(message)
    if not rows:
        return 0
    columns = [str(column) for column in rows[0]]
    for column in columns:
        normalize_identifier(column, field=SINK_COLUMNS_KEY)
    column_defs = [(column, sqlite_type(rows[0][column])) for column in columns]
    insert_sql = build_insert_sql(
        table,
        columns,
        placeholder_style="qmark",
        quote_identifiers=True,
    )
    conn = create_sqlite_connection(database)
    cursor = None
    transactional = mode == "overwrite"
    try:
        cursor = conn.cursor()
        if transactional:
            cursor.execute("BEGIN")
        if mode == "overwrite":
            cursor.execute(
                build_drop_table_sql(
                    table,
                    if_exists=True,
                    quote_identifiers=True,
                )
            )
        cursor.execute(
            build_create_table_sql(
                table,
                column_defs,
                if_not_exists=True,
                quote_identifiers=True,
            )
        )
        values = [[row.get(column) for column in columns] for row in rows]
        cursor.executemany(insert_sql, values)
        conn.commit()
    except BaseException:
        if transactional:
            conn.rollback()
        raise
    finally:
        if cursor is not None:
            cursor.close()
        conn.close()
    return len(rows)
