"""RDBMS sink connector.

Responsibility: Write rows to relational databases via SQLAlchemy or sqlite fallback.
Usage: Use when metadata targets RDBMS sink execution.
Boundary: No source reads or registration wiring.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping
from typing import Optional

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
    executor: Optional[object] = None,
    sqlalchemy_module: Optional[object] = None,
) -> object:
    """Write rows to an RDBMS sink using SQLAlchemy or sqlite fallback."""
    sink_table = metadata.get(SINK_TABLE_KEY)
    if sink_table is None:
        message = f'{SINK_TABLE_KEY} is required for rdbms sink'
        raise ValueError(message)
    table = normalize_identifier(str(sink_table), field=SINK_TABLE_KEY)
    mode = str(metadata.get(SINK_MODE_KEY) or 'append').lower()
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
            metadata.get(SINK_DATABASE_KEY) or metadata.get(SINK_PATH_KEY) or params.get('database')
        )
        return _write_sqlite_rows(
            str(database) if database else '',
            table=table,
            rows=row_list,
            mode=mode,
        )

    execute_sql_attr = getattr(active_executor, 'execute_sql', None)
    execute_sql = None
    if execute_sql_attr is not None:
        execute_sql = require_callable(
            execute_sql_attr,
            message='rdbms executor execute_sql not callable',
        )
    if mode == 'overwrite' and execute_sql is not None:
        execute_sql(
            build_delete_all_sql(
                table,
                quote_identifiers=True,
            )
        )

    if execute_sql is not None:
        columns = [str(column) for column in row_list[0]] if row_list else []
        for column in columns:
            normalize_identifier(column, field=SINK_COLUMNS_KEY)
        if not columns:
            return 0
        sql = build_insert_sql(
            table,
            columns,
            placeholder_style='named',
            quote_identifiers=True,
        )
        for row in row_list:
            execute_sql(sql, row)
        return row_count or 0

    raise AttributeError('rdbms executor does not support execute_sql')
