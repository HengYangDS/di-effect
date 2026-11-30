"""SQL execution mode helpers.

Responsibility: Normalize SQL execution mode selections from metadata.
Usage: Import when adapters choose between the execute and extract flows.
Boundary: No SQL text loading, dispatch, or runtime parameter assembly.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping

from di_effect_adapters.database.sql.keys import SQL_MODE
from di_effect_core.normalize.strings import normalize_non_empty_str

# ============================================================================
# Types and Constants
# ============================================================================

SQL_MODE_EXECUTE = "execute"
SQL_MODE_EXTRACT = "extract"

# ============================================================================
# Public API
# ============================================================================


def resolve_sql_mode(
    metadata: Mapping[str, object] | None = None,
    *,
    mode: str | None = None,
) -> str:
    """Resolve SQL execution mode from metadata or override; unset reads extract."""
    raw = mode
    if raw is None and metadata is not None:
        raw_value = metadata.get(SQL_MODE)
        if raw_value is not None:
            raw = str(raw_value)
    if raw is None:
        return SQL_MODE_EXTRACT
    normalized = normalize_non_empty_str(raw, field=SQL_MODE, lower=True)
    if normalized not in (SQL_MODE_EXECUTE, SQL_MODE_EXTRACT):
        message = f"{SQL_MODE} must be {SQL_MODE_EXECUTE} or {SQL_MODE_EXTRACT}"
        raise ValueError(message)
    return normalized
