"""Pipeline schedule utilities.

Responsibility: Infer schedule granularity and normalize schedule inputs.
Usage: Use when deriving schedule metadata from specs.
Boundary: Does not integrate with schedulers.
"""

# ============================================================================
# Imports
# ============================================================================

from datetime import UTC
from datetime import datetime

from di_effect_core.exceptions.resolution.optional import DependencyError
from di_effect_core.optional.core import OptionalDependency
from di_effect_core.optional.core import optional_available
from di_effect_data.runtime.integrations.dependencies import data_runtime_optional_dependency
from di_effect_data.runtime.integrations.registry import DEPENDENCY_CRONITER

# ============================================================================
# Types and Constants
# ============================================================================

_CRON_FIELD_COUNT = 5
_CRON_BASELINE = datetime(2020, 1, 1, tzinfo=UTC)

# ============================================================================
# Definition Bindings
# ============================================================================

_DEFAULT_CRONITER = data_runtime_optional_dependency(DEPENDENCY_CRONITER)

# ============================================================================
# Public API
# ============================================================================


def infer_schedule_granularity(
    schedule: str,
    *,
    croniter_optional: OptionalDependency = _DEFAULT_CRONITER,
) -> str | None:
    """Infer schedule granularity."""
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
    inferred = infer_schedule_granularity_with_croniter(raw, croniter_optional=croniter_optional)
    if inferred:
        return inferred
    return infer_schedule_granularity_from_fields(lowered)


def infer_schedule_granularity_with_croniter(
    schedule: str,
    *,
    croniter_optional: OptionalDependency,
) -> str | None:
    """Infer schedule granularity with croniter."""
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


def infer_schedule_granularity_from_fields(value: str) -> str | None:
    """Infer schedule granularity from fields."""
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


# ============================================================================
# Private Helpers
# ============================================================================


def _granularity_from_seconds(seconds: float) -> str | None:
    """Return granularity from seconds."""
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
