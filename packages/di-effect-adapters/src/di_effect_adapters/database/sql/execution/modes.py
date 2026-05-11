"""SQL execution mode helpers.

Responsibility: Normalize SQL execution mode selections from metadata.
Usage: Import when adapters choose between execute and fetch flows.
Boundary: No SQL text loading, dispatch, or runtime parameter assembly.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping
from typing import Optional

from di_effect_adapters.database.sql.keys import SQL_MODE
from di_effect_core.normalize.strings import normalize_non_empty_str

# ============================================================================
# Types and Constants
# ============================================================================

SQL_MODE_EXECUTE = 'execute'
SQL_MODE_FETCH = 'fetch'

# ============================================================================
# Public API
# ============================================================================


def resolve_sql_mode(
    metadata: Optional[Mapping[str, object]] = None,
    *,
    mode: Optional[str] = None,
) -> str:
    """Resolve SQL execution mode from metadata or override."""
    raw = mode
    if raw is None and metadata is not None:
        raw_value = metadata.get(SQL_MODE)
        if raw_value is not None:
            raw = str(raw_value)
    if raw is None:
        return SQL_MODE_FETCH
    normalized = normalize_non_empty_str(raw, field=SQL_MODE, lower=True)
    if normalized not in (SQL_MODE_EXECUTE, SQL_MODE_FETCH):
        message = f'{SQL_MODE} must be execute or fetch'
        raise ValueError(message)
    return normalized
