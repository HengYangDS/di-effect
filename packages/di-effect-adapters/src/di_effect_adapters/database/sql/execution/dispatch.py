"""SQL step dispatch helpers.

Responsibility: Dispatch SQL file execution to execute or fetch executor methods.
Usage: Import when SQL-capable connectors run file-backed SQL steps.
Boundary: No connection creation, SQL parsing, or transaction management.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping

from di_effect_adapters.database.sql.execution.modes import SQL_MODE_EXECUTE
from di_effect_adapters.database.sql.execution.modes import SQL_MODE_FETCH
from di_effect_adapters.database.sql.execution.protocols import SqlExecutor
from di_effect_adapters.database.sql.keys import SQL_MODE
from di_effect_core.normalize.strings import normalize_non_empty_str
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
    """Execute or fetch SQL based on mode."""
    if is_resource_uri(path) or path.startswith('file://'):
        path = str(resolve_resource_path(path, resource_type='sql'))
    mode = normalize_non_empty_str(mode, field=SQL_MODE, lower=True)
    if mode == SQL_MODE_EXECUTE:
        return executor.execute_path(path, params)
    if mode == SQL_MODE_FETCH:
        return executor.fetch_path(path, params)
    message = f'{SQL_MODE} must be execute or fetch'
    raise ValueError(message)
