"""DuckDB adapter helpers for di-effect."""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Optional

from di_effect_core.normalize import normalize_non_empty_str
from di_effect_core.optional import optional

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'create_duckdb_connection',
]

# ============================================================================
# Types and Constants
# ============================================================================

_DUCKDB = optional('duckdb')

# ============================================================================
# Public API
# ============================================================================


def create_duckdb_connection(
    path: str = ':memory:',
    *,
    module: Optional[object] = None,
    **kwargs: Any,
) -> Any:
    """Create a DuckDB connection."""
    path = normalize_non_empty_str(path, field='path')
    driver = module or _DUCKDB.require('duckdb')
    connect = getattr(driver, 'connect', None)
    if not callable(connect):
        raise AttributeError('duckdb connect function not found')  # noqa: TRY004
    return connect(path, **kwargs)
