"""Backfill window parsing.

Responsibility: Parse backfill windows and split ranges by granularity.
Usage: Use when planning backfill runs or deriving event windows.
Boundary: Does not schedule or execute backfills.
"""

# ============================================================================
# Imports
# ============================================================================

import calendar
import re
from datetime import datetime
from datetime import timedelta
from datetime import timezone
from typing import Optional
from typing import Tuple

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'parse_backfill_window',
    'parse_event_window',
    'split_backfill_window',
]

# ============================================================================
# Types and Constants
# ============================================================================

_DURATION_RE = re.compile(
    r'^P(?:(?P<days>\d+)D)?(?:T(?:(?P<hours>\d+)H)?(?:(?P<minutes>\d+)M)?(?:(?P<seconds>\d+)S)?)?$'
)

# ============================================================================
# Public API
# ============================================================================


def parse_backfill_window(window: str) -> Tuple[datetime, datetime]:
    """Parse a backfill window string into start/end datetimes.

    Args:
        window (str): Backfill window in `start/end` form.

    Returns:
        Tuple[datetime, datetime]: Tuple of (start, end) datetimes in UTC.

    Raises:
        ValueError: If the window is invalid or end is before start.
    """
    if not window or '/' not in window:
        raise ValueError('backfill window must be start/end')
    start_raw, end_raw = window.split('/', 1)
    start = _parse_datetime(start_raw)
    end = _parse_datetime(end_raw)
    if end <= start:
        raise ValueError('backfill window end must be after start')
    return start, end


def parse_event_window(duration: str) -> timedelta:
    """Parse an ISO-8601 duration string into a timedelta.

    Args:
        duration (str): Duration string (e.g., PT6H).

    Returns:
        timedelta: Parsed timedelta.

    Raises:
        ValueError: If the duration is missing or invalid.
    """
    if not duration:
        raise ValueError('event window duration is required')
    match = _DURATION_RE.match(duration.strip())
    if not match:
        raise ValueError('event window duration must be ISO-8601 (e.g., PT6H)')
    parts = match.groupdict(default='0')
    return timedelta(
        days=int(parts['days']),
        hours=int(parts['hours']),
        minutes=int(parts['minutes']),
        seconds=int(parts['seconds']),
    )


def split_backfill_window(
    window: str,
    *,
    granularity: str,
    max_runs: Optional[int] = None,
) -> Tuple[Tuple[str, str], ...]:
    """Split a backfill window into smaller ranges.

    Args:
        window (str): Backfill window in `start/end` form.
        granularity (str): Split granularity (hour/day/week/month).
        max_runs (Optional[int]): Optional maximum number of ranges to return.

    Returns:
        Tuple[Tuple[str, str], ...]: Tuple of (start, end) ISO timestamps for each range.

    Raises:
        ValueError: If granularity is unsupported or window is invalid.
    """
    start, end = parse_backfill_window(window)
    granularity = granularity.lower()
    ranges = []
    current = start
    while current < end:
        if granularity == 'hour':
            next_dt = current + timedelta(hours=1)
        elif granularity == 'day':
            next_dt = current + timedelta(days=1)
        elif granularity == 'week':
            next_dt = current + timedelta(days=7)
        elif granularity == 'month':
            next_dt = _add_months(current, 1)
        else:
            raise ValueError('unsupported granularity')
        next_dt = min(next_dt, end)
        ranges.append(
            (current.strftime('%Y-%m-%dT%H:%M:%S'), next_dt.strftime('%Y-%m-%dT%H:%M:%S'))
        )
        current = next_dt
        if max_runs is not None and len(ranges) >= max_runs:
            break
    return tuple(ranges)


# ============================================================================
# Private Helpers
# ============================================================================


def _parse_datetime(value: str) -> datetime:
    """Parse datetime.

    Args:
        value (str): Input value.

    Returns:
        datetime: Computed result.
    """
    value = value.strip()
    if 'T' in value:
        return datetime.strptime(value, '%Y-%m-%dT%H:%M:%S').replace(tzinfo=timezone.utc)
    return datetime.strptime(value, '%Y-%m-%d').replace(tzinfo=timezone.utc)


def _add_months(value: datetime, months: int) -> datetime:
    """Return add months.

    Args:
        value (datetime): Input value.
        months (int): Input months.

    Returns:
        datetime: Computed result.
    """
    month_index = value.month - 1 + months
    year = value.year + month_index // 12
    month = month_index % 12 + 1
    day = min(value.day, calendar.monthrange(year, month)[1])
    return value.replace(year=year, month=month, day=day)
