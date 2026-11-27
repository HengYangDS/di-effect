"""RDBMS source connector.

Responsibility: Read rows from relational databases via SQLAlchemy or sqlite fallback.
Usage: Use when metadata targets RDBMS source execution.
Boundary: No sink writes or registration wiring.
"""

# ============================================================================
# Imports
# ============================================================================

import tempfile
from collections.abc import Mapping
from pathlib import Path
from typing import TYPE_CHECKING
from typing import cast

from di_effect_adapters.database.sql.builders.statements import build_select_sql
from di_effect_adapters.database.sql.execution.dispatch import run_sql_step
from di_effect_adapters.database.sql.execution.modes import SQL_MODE_EXECUTE
from di_effect_adapters.database.sql.execution.modes import resolve_sql_mode
from di_effect_adapters.database.sql.execution.parameters import build_sql_params
from di_effect_adapters.database.sql.syntax.identifiers import normalize_identifier
from di_effect_core.optional.core import require_callable
from di_effect_data.io.connectors.access import resolve_params
from di_effect_data.io.connectors.database.rdbms._sqlalchemy import _resolve_sqlalchemy_executor
from di_effect_data.io.connectors.database.rdbms._sqlite import _read_sqlite_rows
from di_effect_data.io.connectors.semantics import SOURCE_PARAMS_KEY
from di_effect_data.io.connectors.semantics import SOURCE_PATH_KEY
from di_effect_data.io.connectors.semantics import SOURCE_TABLE_KEY
from di_effect_data.io.connectors.semantics import SOURCE_URI_KEY
from di_effect_data.io.connectors.tabular.rows import normalize_rows
from di_effect_data.metadata.keys.resource import RESOURCE_TYPE
from di_effect_data.metadata.keys.resource import RESOURCE_TYPE_SQL
from di_effect_data.metadata.keys.resource import RESOURCE_URI

if TYPE_CHECKING:
    from di_effect_adapters.database.sql.execution.protocols import SqlExecutor

# ============================================================================
# Public API
# ============================================================================


def read_rdbms_source(
    metadata: Mapping[str, object],
    *,
    executor: object | None = None,
    sqlalchemy_module: object | None = None,
) -> object:
    """Read rows from an RDBMS source using SQLAlchemy or sqlite fallback."""
    params = resolve_params(metadata, SOURCE_PARAMS_KEY)
    resource_uri = metadata.get(RESOURCE_URI)
    sql_path = str(resource_uri) if resource_uri else None
    table = metadata.get(SOURCE_TABLE_KEY)
    if not sql_path and not table:
        message = f"{SOURCE_TABLE_KEY} or {RESOURCE_URI} is required for rdbms source"
        raise ValueError(message)
    resource_type = metadata.get(RESOURCE_TYPE)
    if resource_type is not None and str(resource_type) != RESOURCE_TYPE_SQL:
        message = f"{RESOURCE_TYPE} must be {RESOURCE_TYPE_SQL} for rdbms source"
        raise ValueError(message)

    sql_mode = resolve_sql_mode(metadata)
    sql_params = build_sql_params(metadata)
    active_executor = executor or _resolve_sqlalchemy_executor(
        metadata,
        params_field=SOURCE_PARAMS_KEY,
        uri_field=SOURCE_URI_KEY,
        sqlalchemy_module=sqlalchemy_module,
    )
    if active_executor is None:
        database = params.get("database") or metadata.get(SOURCE_PATH_KEY)
        return _read_sqlite_rows(
            str(database) if database else "",
            table=str(table) if table else None,
            sql_path=str(sql_path) if sql_path else None,
            params=sql_params,
            mode=sql_mode,
        )

    if sql_path:
        executor_obj = cast("SqlExecutor", active_executor)
        return normalize_rows(
            run_sql_step(executor_obj, path=str(sql_path), params=sql_params, mode=sql_mode)
        )

    fetch_sql_attr = getattr(active_executor, "fetch_sql", None)
    if fetch_sql_attr is not None and sql_mode != SQL_MODE_EXECUTE:
        fetch_sql = require_callable(
            fetch_sql_attr,
            message="rdbms executor fetch_sql not callable",
        )
        table_name = normalize_identifier(str(table), field=SOURCE_TABLE_KEY)
        result = fetch_sql(
            build_select_sql(
                table_name,
                ["*"],
                quote_identifiers=True,
            ),
            sql_params,
        )
        return normalize_rows(result)

    execute_sql_attr = getattr(active_executor, "execute_sql", None)
    if execute_sql_attr is not None:
        execute_sql = require_callable(
            execute_sql_attr,
            message="rdbms executor execute_sql not callable",
        )
        table_name = normalize_identifier(str(table), field=SOURCE_TABLE_KEY)
        return execute_sql(
            build_select_sql(
                table_name,
                ["*"],
                quote_identifiers=True,
            ),
            sql_params,
        )

    table_name = normalize_identifier(str(table), field=SOURCE_TABLE_KEY)
    temp_sql = build_select_sql(
        table_name,
        ["*"],
        quote_identifiers=True,
    )
    with tempfile.NamedTemporaryFile(delete=False, suffix=".sql") as temp_handle:
        temp_handle.write(temp_sql.encode("utf-8"))
        temp_path = Path(temp_handle.name)
    try:
        executor_obj = cast("SqlExecutor", active_executor)
        return normalize_rows(
            run_sql_step(executor_obj, path=str(temp_path), params=sql_params, mode=sql_mode)
        )
    finally:
        if temp_path.exists():
            temp_path.unlink()
