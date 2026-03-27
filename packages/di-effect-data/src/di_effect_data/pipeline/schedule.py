"""Pipeline schedule utilities.

Responsibility: Infer schedule granularity and normalize schedule inputs.
Usage: Use when deriving schedule metadata from specs.
Boundary: Does not integrate with schedulers.
"""

# ============================================================================
# Imports
# ============================================================================

from datetime import datetime
from datetime import timezone
from typing import Optional

from di_effect_core.exceptions.optional import DependencyError
from di_effect_core.optional.core import optional_available

# ============================================================================
# Exports
# ============================================================================

__all__ = []

# ============================================================================
# Types and Constants
# ============================================================================

_CRON_FIELD_COUNT = 5
_CRON_BASELINE = datetime(2020, 1, 1, tzinfo=timezone.utc)

# ============================================================================
# Private Helpers
# ============================================================================


def _infer_schedule_granularity(schedule: str, *, croniter_optional: object) -> Optional[str]:
    """Infer schedule granularity.

    Args:
        schedule (str): Schedule expression to inspect.
        croniter_optional (object): Optional croniter dependency wrapper.

    Returns:
        Optional[str]: Inferred schedule granularity.
    """
    if not schedule or not isinstance(schedule, str):
        return None
    raw = schedule.strip()
    if not raw:
        return None
    lowered = raw.lower()
    keyword = {
        '@hourly': 'hour',
        '@daily': 'day',
        '@weekly': 'week',
        '@monthly': 'month',
    }.get(lowered)
    if keyword:
        return keyword
    inferred = _infer_schedule_granularity_with_croniter(raw, croniter_optional=croniter_optional)
    if inferred:
        return inferred
    return _infer_schedule_granularity_from_fields(lowered)


def _infer_schedule_granularity_with_croniter(
    schedule: str,
    *,
    croniter_optional: object,
) -> Optional[str]:
    """Infer schedule granularity with croniter.

    Args:
        schedule (str): Schedule expression to inspect.
        croniter_optional (object): Optional croniter dependency wrapper.

    Returns:
        Optional[str]: Inferred schedule granularity.
    """
    if croniter_optional is None or not optional_available(croniter_optional):
        return None
    try:
        croniter = croniter_optional.require('croniter')
    except (DependencyError, RuntimeError, ValueError):
        return None
    try:
        base = _CRON_BASELINE
        iterator = croniter.croniter(schedule, base)
        first = iterator.get_next(datetime)
        second = iterator.get_next(datetime)
    except (AttributeError, RuntimeError, TypeError, ValueError):
        return None
    return _granularity_from_seconds((second - first).total_seconds())


def _granularity_from_seconds(seconds: float) -> Optional[str]:
    """Return granularity from seconds.

    Args:
        seconds (float): Interval size in seconds.

    Returns:
        Optional[str]: Inferred schedule granularity.
    """
    if seconds <= 0:
        return None
    day = 24 * 60 * 60
    week = 7 * day
    month = 28 * day
    if seconds < day:
        return 'hour'
    if seconds < week:
        return 'day'
    if seconds < month:
        return 'week'
    return 'month'


def _infer_schedule_granularity_from_fields(value: str) -> Optional[str]:
    """Infer schedule granularity from fields.

    Args:
        value (str): Cron expression to inspect.

    Returns:
        Optional[str]: Inferred schedule granularity.
    """
    parts = value.split()
    if len(parts) != _CRON_FIELD_COUNT:
        return None
    _minute, hour, day, month, dow = parts
    if dow != '*' and day == '*':
        return 'week'
    if day != '*' and month == '*':
        return 'month'
    if hour != '*' and day == '*' and dow == '*':
        return 'day'
    if hour == '*' and day == '*' and dow == '*':
        return 'hour'
    return None
