"""DuckDB source connector.

Responsibility: Read rows from DuckDB-backed sources.
Usage: Use when metadata targets DuckDB source execution.
Boundary: No sink writes or connection lifecycle ownership beyond one operation.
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
from di_effect_adapters.database.sql.builders.statements import build_select_sql
from di_effect_adapters.database.sql.execution.loading import read_sql_file
from di_effect_adapters.database.sql.execution.modes import SQL_MODE_EXECUTE
from di_effect_adapters.database.sql.execution.modes import resolve_sql_mode
from di_effect_adapters.database.sql.execution.parameters import build_sql_params
from di_effect_adapters.database.sql.syntax.identifiers import normalize_identifier
from di_effect_core.optional.core import require_callable
from di_effect_data.io.connectors.access import resolve_params
from di_effect_data.io.connectors.semantics import SOURCE_PARAMS_KEY
from di_effect_data.io.connectors.semantics import SOURCE_PATH_KEY
from di_effect_data.io.connectors.semantics import SOURCE_TABLE_KEY
from di_effect_data.metadata.keys.resource import RESOURCE_TYPE
from di_effect_data.metadata.keys.resource import RESOURCE_TYPE_SQL
from di_effect_data.metadata.keys.resource import RESOURCE_URI

# ============================================================================
# Definition Support
# ============================================================================


class _DuckDbCursor(Protocol):
    """Minimal DuckDB cursor surface used by the source connector."""

    rowcount: int
    description: Optional[Sequence[Sequence[object]]]

    def fetchall(self) -> Sequence[Sequence[object]]:
        """Fetch all rows."""
        ...


class _DuckDbConnection(Protocol):
    """Minimal DuckDB connection surface used by the source connector."""

    def execute(self, sql: str, parameters: object = None) -> _DuckDbCursor:
        """Execute one SQL statement and return a cursor."""
        ...


class _DuckDbConnectionFactory(Protocol):
    """Callable that opens a DuckDB-compatible connection."""

    def __call__(self, database: str, *, module: Optional[object] = None) -> _DuckDbConnection:
        """Open one connection."""
        ...


# ============================================================================
# Public API
# ============================================================================


def read_duckdb_source(
    metadata: Mapping[str, object],
    *,
    module: Optional[object] = None,
    connection_factory: Optional[object] = None,
) -> object:
    """Read rows from a DuckDB source."""
    params = resolve_params(metadata, SOURCE_PARAMS_KEY)
    resource_uri = metadata.get(RESOURCE_URI)
    sql_path = str(resource_uri) if resource_uri else None
    table = metadata.get(SOURCE_TABLE_KEY)
    if not sql_path and not table:
        message = f'{SOURCE_TABLE_KEY} or {RESOURCE_URI} is required for duckdb source'
        raise ValueError(message)
    resource_type = metadata.get(RESOURCE_TYPE)
    if resource_type is not None and str(resource_type) != RESOURCE_TYPE_SQL:
        message = f'{RESOURCE_TYPE} must be {RESOURCE_TYPE_SQL} for duckdb source'
        raise ValueError(message)

    sql_mode = resolve_sql_mode(metadata)
    sql_params = build_sql_params(metadata)
    database = params.get('database') or metadata.get(SOURCE_PATH_KEY)
    return _read_duckdb_rows(
        str(database) if database else '',
        table=str(table) if table else None,
        sql_path=str(sql_path) if sql_path else None,
        params=sql_params,
        mode=sql_mode,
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
    """Read rows from one DuckDB database."""
    if not database:
        message = f'{SOURCE_PARAMS_KEY}.database is required for duckdb source'
        raise ValueError(message)
    factory = connection_factory or create_duckdb_connection
    require_callable(factory, message='duckdb connection factory is not callable')
    connection_factory_typed = cast(_DuckDbConnectionFactory, factory)
    conn = connection_factory_typed(database, module=module)
    try:
        if sql_path:
            sql_text = read_sql_file(sql_path)
            cursor = conn.execute(sql_text, dict(params))
        else:
            if table is None:
                message = f'{SOURCE_TABLE_KEY} is required for duckdb source'
                raise ValueError(message)
            table_name = normalize_identifier(table, field=SOURCE_TABLE_KEY)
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
