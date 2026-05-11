"""UTC time helpers.

Responsibility: Standardize UTC clock values and string rendering.
Usage: Use for repository timestamps, run identifiers, and date policies.
Boundary: No logging, persistence, scheduling, or external time sources.
"""

# ============================================================================
# Imports
# ============================================================================

from datetime import date
from datetime import datetime
from datetime import timezone

# ============================================================================
# Public API
# ============================================================================


def utc_datetime() -> datetime:
    """Return the current UTC datetime."""
    return datetime.now(timezone.utc)


def format_utc_timestamp(value: datetime, *, suffix: str = 'Z') -> str:
    """Return one datetime as a canonical UTC timestamp string."""
    return _resolve_utc_datetime(value).strftime('%Y-%m-%dT%H:%M:%S') + suffix


def utc_now(*, suffix: str = 'Z') -> str:
    """Return a canonical UTC timestamp string."""
    return format_utc_timestamp(utc_datetime(), suffix=suffix)


def utc_now_iso(*, timespec: str = 'auto') -> str:
    """Return the current UTC datetime as an ISO string."""
    return utc_datetime().isoformat(timespec=timespec)


def utc_now_format(format_string: str) -> str:
    """Return the current UTC datetime rendered with one strftime format."""
    return utc_datetime().strftime(format_string)


def utc_today() -> date:
    """Return the current UTC calendar date."""
    return utc_datetime().date()


def format_utc_token(value: datetime, *, separator: str = 'T', suffix: str = 'Z') -> str:
    """Return one datetime as a compact UTC token."""
    return _resolve_utc_datetime(value).strftime(f'%Y%m%d{separator}%H%M%S') + suffix


def utc_now_token(*, separator: str = 'T', suffix: str = 'Z') -> str:
    """Return a compact UTC token for the current time."""
    return format_utc_token(utc_datetime(), separator=separator, suffix=suffix)


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_utc_datetime(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)
