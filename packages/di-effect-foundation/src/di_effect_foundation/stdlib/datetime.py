"""ISO date and datetime parsing helpers."""

# ============================================================================
# Imports
# ============================================================================

import datetime

# ============================================================================
# Public API
# ============================================================================


def parse_isoformat(value: str) -> datetime.date | datetime.datetime:
    """Parse one ISO 8601 date or datetime string."""
    raw = value.strip()
    if 'T' in raw or ' ' in raw:
        return datetime_fromisoformat(raw)
    return date_fromisoformat(raw)


def date_fromisoformat(value: str) -> datetime.date:
    """Parse a strict ISO date string."""
    return datetime.date.fromisoformat(value.strip())


def datetime_fromisoformat(value: str) -> datetime.datetime:
    """Parse one ISO datetime string."""
    return datetime.datetime.fromisoformat(value.strip())
