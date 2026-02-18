"""DuckDB adapter helpers for di-effect.

Responsibility: Adapt duckDB adapter helpers for di-effect.
Usage: Use to bridge external systems into di-effect.
Boundary: No orchestration or lifecycle management beyond the adapter surface.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Optional

from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.optional.core import optional

# ============================================================================
# Dependency Guard
# ============================================================================

_DUCKDB = optional('duckdb')

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'create_duckdb_connection',
]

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
