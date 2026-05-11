"""DuckDB sink connector.

Responsibility: Write rows into DuckDB-backed sinks.
Usage: Use when metadata targets DuckDB sink execution.
Boundary: No source reads or connection lifecycle ownership beyond one operation.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import cast

from typing_extensions import Protocol

from di_effect_adapters.database.backends.duckdb import create_duckdb_connection
from di_effect_adapters.database.sql.builders.statements import build_create_table_sql
from di_effect_adapters.database.sql.builders.statements import build_drop_table_sql
from di_effect_adapters.database.sql.builders.statements import build_insert_sql
from di_effect_adapters.database.sql.syntax.identifiers import normalize_identifier
from di_effect_core.optional.core import require_callable
from di_effect_data.io.connectors.access import resolve_params
from di_effect_data.io.connectors.semantics import SINK_COLUMNS_KEY
from di_effect_data.io.connectors.semantics import SINK_DATABASE_KEY
from di_effect_data.io.connectors.semantics import SINK_MODE_KEY
from di_effect_data.io.connectors.semantics import SINK_PARAMS_KEY
from di_effect_data.io.connectors.semantics import SINK_PATH_KEY
from di_effect_data.io.connectors.semantics import SINK_TABLE_KEY
from di_effect_data.io.connectors.tabular.rows import coerce_row_payload
from di_effect_data.io.connectors.tabular.sqlite import sqlite_type

# ============================================================================
# Definition Support
# ============================================================================


class _DuckDbConnection(Protocol):
    """Minimal DuckDB connection surface used by the sink connector."""

    def execute(self, sql: str, parameters: object = None) -> object:
        """Execute one SQL statement."""
        ...


class _DuckDbConnectionFactory(Protocol):
    """Callable that opens a DuckDB-compatible connection."""

    def __call__(self, database: str, *, module: Optional[object] = None) -> _DuckDbConnection:
        """Open one connection."""
        ...


# ============================================================================
# Public API
# ============================================================================


def write_duckdb_sink(
    metadata: Mapping[str, object],
    rows: object,
    *,
    module: Optional[object] = None,
    connection_factory: Optional[object] = None,
) -> object:
    """Write rows to a DuckDB sink."""
    sink_table = metadata.get(SINK_TABLE_KEY)
    if sink_table is None:
        message = f'{SINK_TABLE_KEY} is required for duckdb sink'
        raise ValueError(message)
    table = normalize_identifier(str(sink_table), field=SINK_TABLE_KEY)
    mode = str(metadata.get(SINK_MODE_KEY) or 'append').lower()
    row_list, _ = coerce_row_payload(rows)
    params = resolve_params(metadata, SINK_PARAMS_KEY)
    database = (
        metadata.get(SINK_DATABASE_KEY) or metadata.get(SINK_PATH_KEY) or params.get('database')
    )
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


def _write_duckdb_rows(
    database: str,
    *,
    table: str,
    rows: Sequence[Mapping[str, object]],
    mode: str,
    module: Optional[object],
    connection_factory: Optional[object],
) -> int:
    """Write rows into one DuckDB database."""
    if not database:
        message = f'{SINK_DATABASE_KEY} is required for duckdb sink'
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
        placeholder_style='qmark',
        quote_identifiers=True,
    )
    factory = connection_factory or create_duckdb_connection
    require_callable(factory, message='duckdb connection factory is not callable')
    connection_factory_typed = cast(_DuckDbConnectionFactory, factory)
    conn = connection_factory_typed(database, module=module)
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
