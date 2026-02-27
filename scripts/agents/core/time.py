"""ACP-2 time helpers."""

# ============================================================================
# Imports
# ============================================================================

from datetime import datetime
from datetime import timezone
from typing import Optional

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    '_now_ts',
    '_parse_ts',
]

# ============================================================================
# Helpers
# ============================================================================


def _now_ts() -> str:
    return datetime.now(timezone.utc).isoformat(timespec='seconds').replace('+00:00', 'Z')


def _parse_ts(value: Optional[str]) -> Optional[datetime]:
    if not value:
        return None
    raw = value.strip()
    if raw.endswith('Z'):
        raw = raw[:-1] + '+00:00'
    try:
        return datetime.fromisoformat(raw)
    except ValueError:
        return None
