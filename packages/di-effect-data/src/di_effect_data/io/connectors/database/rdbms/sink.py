"""RDBMS sink connector.

Responsibility: Write rows to relational databases via SQLAlchemy or sqlite fallback.
Usage: Use when metadata targets RDBMS sink execution.
Boundary: No source reads or registration wiring.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable
from collections.abc import Mapping
from collections.abc import Sequence

from di_effect_adapters.database.sql.builders.statements import build_delete_all_sql
from di_effect_adapters.database.sql.builders.statements import build_insert_sql
from di_effect_adapters.database.sql.syntax.identifiers import normalize_identifier
from di_effect_core.optional.core import require_callable
from di_effect_data.io.connectors.access import resolve_params
from di_effect_data.io.connectors.database.rdbms._sqlalchemy import _resolve_sqlalchemy_executor
from di_effect_data.io.connectors.database.rdbms._sqlite import _write_sqlite_rows
from di_effect_data.io.connectors.semantics import SINK_COLUMNS_KEY
from di_effect_data.io.connectors.semantics import SINK_DATABASE_KEY
from di_effect_data.io.connectors.semantics import SINK_MODE_KEY
from di_effect_data.io.connectors.semantics import SINK_PARAMS_KEY
from di_effect_data.io.connectors.semantics import SINK_PATH_KEY
from di_effect_data.io.connectors.semantics import SINK_TABLE_KEY
from di_effect_data.io.connectors.semantics import SINK_URI_KEY
from di_effect_data.io.connectors.tabular.rows import coerce_row_payload

# ============================================================================
# Public API
# ============================================================================


def write_rdbms_sink(
    metadata: Mapping[str, object],
    rows: object,
    *,
    executor: object | None = None,
    sqlalchemy_module: object | None = None,
) -> object:
    """Write rows to an RDBMS sink using SQLAlchemy or sqlite fallback."""
    sink_table = metadata.get(SINK_TABLE_KEY)
    if sink_table is None:
        message = f"{SINK_TABLE_KEY} is required for rdbms sink"
        raise ValueError(message)
    table = normalize_identifier(str(sink_table), field=SINK_TABLE_KEY)
    mode = str(metadata.get(SINK_MODE_KEY) or "append").lower()
    row_list, row_count = coerce_row_payload(rows)

    active_executor = executor or _resolve_sqlalchemy_executor(
        metadata,
        params_field=SINK_PARAMS_KEY,
        uri_field=SINK_URI_KEY,
        sqlalchemy_module=sqlalchemy_module,
    )
    if active_executor is None:
        params = resolve_params(metadata, SINK_PARAMS_KEY)
        database = (
            metadata.get(SINK_DATABASE_KEY) or metadata.get(SINK_PATH_KEY) or params.get("database")
        )
        return _write_sqlite_rows(
            str(database) if database else "",
            table=table,
            rows=row_list,
            mode=mode,
        )

    execute_sql_attr = getattr(active_executor, "execute_sql", None)
    execute_sql = None
    if execute_sql_attr is not None:
        execute_sql = require_callable(
            execute_sql_attr,
            message="rdbms executor execute_sql not callable",
        )
    if execute_sql is None:
        raise AttributeError("rdbms executor does not support execute_sql")

    columns = [str(column) for column in row_list[0]] if row_list else []
    for column in columns:
        normalize_identifier(column, field=SINK_COLUMNS_KEY)
    if not columns:
        return 0
    sql = build_insert_sql(
        table,
        columns,
        placeholder_style="named",
        quote_identifiers=True,
    )
    delete_sql = (
        build_delete_all_sql(
            table,
            quote_identifiers=True,
        )
        if mode == "overwrite"
        else None
    )
    _execute_batch(active_executor, execute_sql, delete_sql, sql, row_list)
    return row_count or 0


def _execute_batch(
    executor: object,
    execute_sql: Callable[..., object],
    delete_sql: str | None,
    insert_sql: str,
    rows: Sequence[Mapping[str, object]],
) -> None:
    """Run the optional delete and inserts, inside a transaction when supported."""
    transaction_attr = getattr(executor, "transaction", None)
    if callable(transaction_attr):
        with transaction_attr() as scoped_executor:
            scoped_execute = require_callable(
                getattr(scoped_executor, "execute_sql", None),
                message="rdbms executor execute_sql not callable",
            )
            if delete_sql is not None:
                scoped_execute(delete_sql)
            for row in rows:
                scoped_execute(insert_sql, row)
        return
    if delete_sql is not None:
        execute_sql("BEGIN")
        try:
            execute_sql(delete_sql)
            for row in rows:
                execute_sql(insert_sql, row)
        except BaseException:
            execute_sql("ROLLBACK")
            raise
        execute_sql("COMMIT")
        return
    for row in rows:
        execute_sql(insert_sql, row)
