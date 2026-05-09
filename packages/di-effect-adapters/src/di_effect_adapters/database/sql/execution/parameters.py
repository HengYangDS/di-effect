"""SQL runtime parameter helpers.

Responsibility: Build SQL parameter mappings from metadata and runtime context.
Usage: Import when SQL-capable connectors materialize runtime-bound parameters.
Boundary: No SQL execution, file loading, or executor dispatch.
"""

# ============================================================================
# Imports
# ============================================================================

from datetime import date
from datetime import datetime
from typing import Mapping
from typing import Optional
from typing import cast

from di_effect_adapters.database.sql.keys import SQL_PARAMS

# ============================================================================
# Public API
# ============================================================================


def build_sql_params(
    metadata: Mapping[str, object],
    runtime_ctx: Optional[Mapping[str, object]] = None,
) -> Mapping[str, object]:
    """Build SQL params from metadata and runtime context."""
    raw_params = metadata.get(SQL_PARAMS, {})
    if raw_params and not isinstance(raw_params, Mapping):
        message = f'{SQL_PARAMS} must be a mapping'
        raise TypeError(message)
    params = dict(cast(Mapping[str, object], raw_params) or {})
    schedule_time = None if runtime_ctx is None else runtime_ctx.get('schedule_time')
    if 'ds' not in params:
        ds_value = _normalize_schedule_partition(schedule_time)
        if ds_value:
            params['ds'] = ds_value
    return params


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_schedule_partition(value: object) -> Optional[str]:
    """Normalize one schedule value into a `ds` partition string."""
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
