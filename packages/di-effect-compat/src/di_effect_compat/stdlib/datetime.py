"""Compatibility helpers for ISO date and datetime parsing.

Responsibility: Provide Python 3.6-safe ISO parsing helpers.
Usage: Import instead of direct ``date``/``datetime`` ``fromisoformat`` calls.
Boundary: Pure parsing helpers only; no clock or timezone policy.
"""

# ============================================================================
# Imports
# ============================================================================

import datetime
import time
from typing import Optional
from typing import Tuple
from typing import Union

# ============================================================================
# Types and Constants
# ============================================================================

_DATE_FORMAT = '%Y-%m-%d'
_DATETIME_FORMATS = (
    '%Y-%m-%dT%H:%M:%S.%f',
    '%Y-%m-%dT%H:%M:%S',
    '%Y-%m-%d %H:%M:%S.%f',
    '%Y-%m-%d %H:%M:%S',
)
_TZ_SUFFIX_LEN = 6
_TZ_SUFFIX_LEN_COMPACT = 5
_TZ_COLON_INDEX = 3
_DATETIME_SEPARATOR_INDEX = 10
_BASE_DATETIME_LEN = 19
_MAX_FRACTION_DIGITS = 6
_MAX_TZ_HOUR = 23
_MAX_TZ_MINUTE = 59

# ============================================================================
# Public API
# ============================================================================


def parse_isoformat(value: str) -> Union[datetime.date, datetime.datetime]:
    """Parse one ISO 8601 date or datetime string.

    Supports the repository's observed input surface:
    ``YYYY-MM-DD``, ``YYYY-MM-DDTHH:MM:SS[.ffffff]``, optional ``Z`` suffix,
    and ``+HH:MM`` or ``+HHMM`` offsets.
    """
    raw = value.strip()
    if not raw:
        raise ValueError(_invalid_iso_message(value))

    normalized = _normalize_iso(raw)
    base, tz_suffix = _split_iso_tz(normalized)

    for fmt in _DATETIME_FORMATS:
        parsed = _parse_datetime_value(base, tz_suffix, fmt)
        if parsed is not None:
            return parsed

    if tz_suffix is not None and _parse_tzinfo(tz_suffix) is None:
        raise ValueError(_invalid_iso_message(value))
    return date_fromisoformat(base)


def date_fromisoformat(value: str) -> datetime.date:
    """Parse a strict ``YYYY-MM-DD`` date string."""
    raw = value.strip()
    if not raw:
        raise ValueError(_invalid_iso_message(value))
    try:
        parsed = time.strptime(raw, _DATE_FORMAT)
    except ValueError as exc:
        raise ValueError(_invalid_iso_message(value)) from exc
    return datetime.date(parsed.tm_year, parsed.tm_mon, parsed.tm_mday)


def datetime_fromisoformat(value: str) -> datetime.datetime:
    """Parse one ISO datetime string with Python 3.6-safe behavior."""
    parsed = parse_isoformat(value)
    if isinstance(parsed, datetime.datetime):
        return parsed
    return datetime.datetime.combine(parsed, datetime.time())


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_iso(value: str) -> str:
    """Normalize one ISO token for manual parsing."""
    if value.endswith('Z'):
        return value[:-1] + '+00:00'
    return value


def _split_iso_tz(value: str) -> Tuple[str, Optional[str]]:
    """Split an ISO token into base and optional timezone suffix."""
    if (
        len(value) >= _TZ_SUFFIX_LEN
        and value[-_TZ_SUFFIX_LEN] in '+-'
        and value[-_TZ_COLON_INDEX] == ':'
    ):
        return value[:-_TZ_SUFFIX_LEN], value[-_TZ_SUFFIX_LEN:]
    if len(value) >= _TZ_SUFFIX_LEN_COMPACT:
        suffix = value[-_TZ_SUFFIX_LEN_COMPACT:]
        if suffix[0] in '+-' and suffix[1:3].isdigit() and suffix[3:].isdigit():
            return value[:-_TZ_SUFFIX_LEN_COMPACT], suffix
    return value, None


def _normalize_tz_suffix(value: str) -> str:
    """Normalize a compact timezone suffix to ``+HH:MM``."""
    if len(value) == _TZ_SUFFIX_LEN_COMPACT:
        return value[:3] + ':' + value[3:]
    return value


def _parse_tzinfo(value: Optional[str]) -> Optional[datetime.tzinfo]:
    """Parse one timezone suffix into ``tzinfo``."""
    if value is None:
        return None
    normalized = _normalize_tz_suffix(value)
    if len(normalized) != _TZ_SUFFIX_LEN or normalized[0] not in '+-':
        return None
    if normalized[_TZ_COLON_INDEX] != ':':
        return None
    try:
        hours = int(normalized[1:_TZ_COLON_INDEX])
        minutes = int(normalized[_TZ_COLON_INDEX + 1 :])
    except ValueError:
        return None
    if hours > _MAX_TZ_HOUR or minutes > _MAX_TZ_MINUTE:
        return None
    delta = datetime.timedelta(hours=hours, minutes=minutes)
    if normalized[0] == '-':
        delta = -delta
    return datetime.timezone(delta)


def _parse_microseconds(value: str, *, expected: bool) -> Optional[int]:
    """Parse optional fractional seconds into microseconds."""
    if '.' not in value:
        return 0 if not expected else None
    if not expected:
        return None
    _, fraction = value.split('.', 1)
    if not fraction.isdigit() or len(fraction) > _MAX_FRACTION_DIGITS:
        return None
    return int(fraction.ljust(_MAX_FRACTION_DIGITS, '0'))


def _parse_datetime_value(
    base: str,
    tz_suffix: Optional[str],
    fmt: str,
) -> Optional[datetime.datetime]:
    """Parse one datetime candidate."""
    separator = 'T' if 'T' in fmt else ' '
    if len(base) < _BASE_DATETIME_LEN or base[_DATETIME_SEPARATOR_INDEX] != separator:
        return None

    expected_fraction = '%f' in fmt
    microseconds = _parse_microseconds(base, expected=expected_fraction)
    if microseconds is None:
        return None

    token = base.split('.', 1)[0] if expected_fraction else base
    if not expected_fraction and len(token) != _BASE_DATETIME_LEN:
        return None
    parse_fmt = f'%Y-%m-%d{separator}%H:%M:%S'
    try:
        parsed = time.strptime(token, parse_fmt)
    except ValueError:
        return None

    tzinfo = _parse_tzinfo(tz_suffix)
    if tz_suffix is not None and tzinfo is None:
        return None
    return datetime.datetime(
        parsed.tm_year,
        parsed.tm_mon,
        parsed.tm_mday,
        parsed.tm_hour,
        parsed.tm_min,
        parsed.tm_sec,
        microseconds,
        tzinfo=tzinfo,
    )


def _invalid_iso_message(value: str) -> str:
    """Build a consistent ISO parsing error message."""
    return f'Invalid isoformat: {value!r}'
