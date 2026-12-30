"""DuckDB sink connector.

Responsibility: Write rows into DuckDB-backed sinks.
Usage: Use when metadata targets DuckDB sink execution.
Boundary: No source reads or connection lifecycle ownership beyond one operation.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable
from collections.abc import Mapping
from collections.abc import Sequence
from typing import Protocol
from typing import cast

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
# Public API
# ============================================================================


def write_duckdb_sink(
    metadata: Mapping[str, object],
    rows: object,
    *,
    module: object | None = None,
    connection_factory: object | None = None,
) -> object:
    """Write rows to a DuckDB sink."""
    sink_table = metadata.get(SINK_TABLE_KEY)
    if sink_table is None:
        message = f"{SINK_TABLE_KEY} is required for duckdb sink"
        raise ValueError(message)
    table = normalize_identifier(str(sink_table), field=SINK_TABLE_KEY)
    mode = str(metadata.get(SINK_MODE_KEY) or "append").lower()
    row_list, _ = coerce_row_payload(rows)
    params = resolve_params(metadata, SINK_PARAMS_KEY)
    database = (
        metadata.get(SINK_DATABASE_KEY) or metadata.get(SINK_PATH_KEY) or params.get("database")
    )
    return _write_duckdb_rows(
        str(database) if database else "",
        table=table,
        rows=row_list,
        mode=mode,
        module=module,
        connection_factory=connection_factory,
    )


# ============================================================================
# Private Helpers
# ============================================================================


class _DuckDbConnection(Protocol):
    """Minimal DuckDB connection surface used by the sink connector."""

    def execute(self, sql: str, parameters: object = None) -> object:
        """Execute one SQL statement."""
        ...


class _DuckDbConnectionFactory(Protocol):
    """Callable that opens a DuckDB-compatible connection."""

    def __call__(self, database: str, *, module: object | None = None) -> _DuckDbConnection:
        """Open one connection."""
        ...


def _column_defs(rows: Sequence[Mapping[str, object]]) -> list[tuple[str, str]]:
    """Return each column and its type; refuse rows that do not share one key set."""
    first_keys = set(rows[0].keys())
    for row in rows[1:]:
        if set(row.keys()) != first_keys:
            raise ValueError("duckdb sink rows must share one set of keys")
    column_defs: list[tuple[str, str]] = []
    for column in rows[0]:
        name = str(column)
        normalize_identifier(name, field=SINK_COLUMNS_KEY)
        column_defs.append((name, _column_type(rows, name)))
    return column_defs


def _in_transaction(
    conn: _DuckDbConnection, *, transactional: bool, write: Callable[[], None]
) -> None:
    """Run write inside one explicit transaction when asked, rolling back on failure."""
    if not transactional:
        write()
        return
    conn.execute("BEGIN")
    try:
        write()
    except BaseException:
        conn.execute("ROLLBACK")
        raise
    conn.execute("COMMIT")


def _column_type(rows: Sequence[Mapping[str, object]], column: str) -> str:
    """Infer one column type across every row; NULLs yield and int widens to REAL."""
    types = {sqlite_type(row.get(column)) for row in rows if row.get(column) is not None}
    if not types or types == {"INTEGER"}:
        return "INTEGER" if types else "TEXT"
    if types <= {"INTEGER", "REAL"}:
        return "REAL"
    return "TEXT"


def _write_duckdb_rows(
    database: str,
    *,
    table: str,
    rows: Sequence[Mapping[str, object]],
    mode: str,
    module: object | None,
    connection_factory: object | None,
) -> int:
    """Write rows into one DuckDB database."""
    if not database:
        message = f"{SINK_DATABASE_KEY} is required for duckdb sink"
        raise ValueError(message)
    if not rows:
        return 0
    column_defs = _column_defs(rows)
    columns = [column for column, _ in column_defs]
    insert_sql = build_insert_sql(
        table,
        columns,
        placeholder_style="qmark",
        quote_identifiers=True,
    )
    factory = connection_factory or create_duckdb_connection
    require_callable(factory, message="duckdb connection factory is not callable")
    connection_factory_typed = cast("_DuckDbConnectionFactory", factory)
    conn = connection_factory_typed(database, module=module)
    values = [[row.get(column) for column in columns] for row in rows]

    def write() -> None:
        if mode == "overwrite":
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
        executemany = getattr(conn, "executemany", None)
        if callable(executemany):
            executemany(insert_sql, values)
        else:
            for row in values:
                conn.execute(insert_sql, row)

    try:
        _in_transaction(conn, transactional=mode == "overwrite", write=write)
    finally:
        closer = getattr(conn, "close", None)
        if callable(closer):
            closer()
    return len(rows)
