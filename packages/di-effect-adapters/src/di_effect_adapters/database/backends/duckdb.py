"""DuckDB adapter helpers for di-effect.

Responsibility: Adapt duckDB adapter helpers for di-effect.
Usage: Use to bridge external systems into di-effect.
Boundary: No orchestration or lifecycle management beyond the adapter surface.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional

from di_effect_adapters.integrations.dependencies import adapter_optional_dependency
from di_effect_adapters.integrations.registry import DEPENDENCY_DUCKDB
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.optional.core import require_callable

# ============================================================================
# Types and Constants
# ============================================================================

_DUCKDB = adapter_optional_dependency(DEPENDENCY_DUCKDB)

# ============================================================================
# Public API
# ============================================================================


def create_duckdb_connection(
    path: str = ':memory:',
    *,
    module: Optional[object] = None,
    **kwargs: object,
) -> object:
    """Create a DuckDB connection."""
    path = normalize_non_empty_str(path, field='path')
    driver = module or _DUCKDB.require('duckdb')
    connect = getattr(driver, 'connect', None)
    connect = require_callable(connect, message='duckdb connect function not found')
    return connect(path, **kwargs)
