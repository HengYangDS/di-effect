"""Control-plane time helpers.

Responsibility: Standardize timestamp formatting and parsing for control-plane metadata.
Usage: Call now_ts() for UTC timestamps and parse_ts() for stored values.
Boundary: Uses only local clock; no external time sources.
"""

# ============================================================================
# Imports
# ============================================================================

from datetime import datetime
from typing import Optional

from di_effect_compat.stdlib.datetime import datetime_fromisoformat
from di_effect_stdlib.runtime.time import utc_now

# ============================================================================
# Public API
# ============================================================================


def now_ts() -> str:
    """Return the current UTC timestamp in ISO 8601 format."""
    return utc_now()


def parse_ts(value: Optional[str]) -> Optional[datetime]:
    """Parse a control-plane timestamp string into a datetime."""
    if not value:
        return None
    raw = value.strip()
    if raw.endswith('Z'):
        raw = raw[:-1] + '+00:00'
    try:
        return datetime_fromisoformat(raw)
    except ValueError:
        return None
