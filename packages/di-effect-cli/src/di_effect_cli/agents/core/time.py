"""Control-plane time helpers.

Responsibility: Standardize timestamp formatting and parsing for control-plane metadata.
Usage: Call now_ts() for UTC timestamps and parse_ts() for stored values.
Boundary: Uses only local clock; no external time sources.
"""

# ============================================================================
# Imports
# ============================================================================

from datetime import datetime
from datetime import timezone
from typing import Optional

from di_effect_compat.datetime import datetime_fromisoformat

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'now_ts',
    'parse_ts',
]

# ============================================================================
# Public API
# ============================================================================


def now_ts() -> str:
    """Return the current UTC timestamp in ISO 8601 format.

    Returns:
        str: ISO 8601 timestamp string in UTC.
    """
    return datetime.now(timezone.utc).isoformat(timespec='seconds').replace('+00:00', 'Z')


def parse_ts(value: Optional[str]) -> Optional[datetime]:
    """Parse a control-plane timestamp string into a datetime.

    Args:
        value (Optional[str]): Timestamp string, typically with a `Z` suffix.

    Returns:
        Optional[datetime]: Parsed datetime in UTC, or None when invalid.
    """
    if not value:
        return None
    raw = value.strip()
    if raw.endswith('Z'):
        raw = raw[:-1] + '+00:00'
    try:
        return datetime_fromisoformat(raw)
    except ValueError:
        return None
