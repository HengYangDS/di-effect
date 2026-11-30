"""SQL step dispatch helpers.

Responsibility: Dispatch SQL file steps to the executor method that the mode names.
Usage: Import when SQL-capable connectors run file-backed SQL steps.
Boundary: No connection creation, SQL parsing, or transaction management.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping

from di_effect_adapters.database.sql.execution.modes import SQL_MODE_EXECUTE
from di_effect_adapters.database.sql.execution.modes import resolve_sql_mode
from di_effect_adapters.database.sql.execution.protocols import SqlExecutor
from di_effect_stdlib.resources.resolver import is_resource_uri
from di_effect_stdlib.resources.resolver import resolve_resource_path

# ============================================================================
# Public API
# ============================================================================


def run_sql_step(
    executor: SqlExecutor,
    *,
    path: str,
    params: Mapping[str, object],
    mode: str,
) -> object:
    """Run a SQL file: `execute` calls `execute_path`, `extract` calls `fetch_path`."""
    resolved_mode = resolve_sql_mode(mode=mode)
    if is_resource_uri(path) or path.startswith("file://"):
        path = str(resolve_resource_path(path, resource_type="sql"))
    if resolved_mode == SQL_MODE_EXECUTE:
        return executor.execute_path(path, params)
    return executor.fetch_path(path, params)
