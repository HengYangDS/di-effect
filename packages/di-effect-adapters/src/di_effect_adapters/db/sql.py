"""SQL execution helpers.

Responsibility: Define SQL executor protocol and build SQL params.
Usage: Use to run SQL steps with injected executors.
Boundary: Does not manage connections or transactions.
"""

# ============================================================================
# Imports
# ============================================================================

from datetime import date
from datetime import datetime
from typing import Mapping
from typing import Optional
from typing import cast

from typing_extensions import Protocol

from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_adapters.db.sql_keys import SQL_MODE
from di_effect_adapters.db.sql_keys import SQL_PARAMS
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.resources.resolver import is_resource_uri
from di_effect_stdlib.resources.resolver import resolve_resource_path

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'SqlExecutor',
    'build_sql_params',
    'read_sql_file',
    'resolve_sql_mode',
    'run_sql_step',
]

# ============================================================================
# Types and Constants
# ============================================================================

SQL_MODE_EXECUTE = 'execute'
SQL_MODE_FETCH = 'fetch'

# ============================================================================
# Protocols
# ============================================================================


class SqlExecutor(Protocol):
    """Minimal SQL executor protocol."""

    def execute_path(self, path: str, params: Mapping[str, object]) -> object:
        """Execute SQL from a file path.

        Args:
            path (str): Filesystem path.
            params (Mapping[str, object]): Input params.

        Returns:
            object: Computed result.
        """

    def fetch_path(self, path: str, params: Mapping[str, object]) -> object:
        """Fetch results from SQL in a file path.

        Args:
            path (str): Filesystem path.
            params (Mapping[str, object]): Input params.

        Returns:
            object: Computed result.
        """


# ============================================================================
# Public API
# ============================================================================


def read_sql_file(path: str) -> str:
    """Read SQL contents from a file path or resource URI.

    Args:
        path (str): Filesystem path.

    Returns:
        str: Computed result.
    """
    normalized = normalize_non_empty_str(path, field='path')
    resolved = resolve_resource_path(normalized, resource_type='sql')
    return read_text(resolved, encoding='utf-8')


def resolve_sql_mode(
    metadata: Optional[Mapping[str, object]] = None,
    *,
    mode: Optional[str] = None,
) -> str:
    """Resolve SQL execution mode from metadata or override.

    Args:
        metadata (Optional[Mapping[str, object]]): Metadata mapping.
        mode (Optional[str]): Input mode.

    Returns:
        str: Computed result.

    Raises:
        ValueError: Raised when the operation fails.
    """
    raw = mode
    if raw is None and metadata is not None:
        raw_value = metadata.get(SQL_MODE)
        if raw_value is not None:
            raw = str(raw_value)
    if raw is None:
        return SQL_MODE_FETCH
    normalized = normalize_non_empty_str(raw, field=SQL_MODE, lower=True)
    if normalized not in (SQL_MODE_EXECUTE, SQL_MODE_FETCH):
        message = '{0} must be execute or fetch'.format(SQL_MODE)
        raise ValueError(message)
    return normalized


def build_sql_params(
    metadata: Mapping[str, object],
    runtime_ctx: Optional[Mapping[str, object]] = None,
) -> Mapping[str, object]:
    """Build SQL params from metadata and runtime context.

    Args:
        metadata (Mapping[str, object]): Metadata mapping.
        runtime_ctx (Optional[Mapping[str, object]]): Input runtime ctx.

    Returns:
        Mapping[str, object]: Computed result.

    Raises:
        TypeError: Raised when the operation fails.
    """
    raw_params = metadata.get(SQL_PARAMS, {})
    if raw_params and not isinstance(raw_params, Mapping):
        message = '{0} must be a mapping'.format(SQL_PARAMS)
        raise TypeError(message)
    params = dict(cast(Mapping[str, object], raw_params) or {})
    schedule_time = None if runtime_ctx is None else runtime_ctx.get('schedule_time')
    if 'ds' not in params:
        ds_value = _normalize_schedule_value(schedule_time)
        if ds_value:
            params['ds'] = ds_value
    return params


def run_sql_step(
    executor: SqlExecutor,
    *,
    path: str,
    params: Mapping[str, object],
    mode: str,
) -> object:
    """Execute or fetch SQL based on mode.

    Args:
        executor (SqlExecutor): Input executor.
        path (str): Filesystem path.
        params (Mapping[str, object]): Input params.
        mode (str): Input mode.

    Returns:
        object: Computed result.

    Raises:
        ValueError: Raised when the operation fails.
    """
    if is_resource_uri(path) or path.startswith('file://'):
        path = str(resolve_resource_path(path, resource_type='sql'))
    mode = normalize_non_empty_str(mode, field=SQL_MODE, lower=True)
    if mode == SQL_MODE_EXECUTE:
        return executor.execute_path(path, params)
    if mode == SQL_MODE_FETCH:
        return executor.fetch_path(path, params)
    message = '{0} must be execute or fetch'.format(SQL_MODE)
    raise ValueError(message)


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_schedule_value(value: object) -> Optional[str]:
    """Normalize schedule value.

    Args:
        value (object): Input value.

    Returns:
        Optional[str]: Computed result.
    """
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()
    text = str(value)
    if not text:
        return None
    return text[:10]
