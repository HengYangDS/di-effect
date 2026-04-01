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
# Exports
# ============================================================================

__all__ = [
    'date_fromisoformat',
    'datetime_fromisoformat',
    'parse_isoformat',
]

# ============================================================================
# Types and Constants
# ============================================================================

ParsedIsoValue = Union[datetime.date, datetime.datetime]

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


def parse_isoformat(value: str) -> ParsedIsoValue:
    """Parse one ISO 8601 date or datetime string.

    Supports the repository's observed input surface:
    ``YYYY-MM-DD``, ``YYYY-MM-DDTHH:MM:SS[.ffffff]``, optional ``Z`` suffix,
    and ``+HH:MM`` or ``+HHMM`` offsets.

    Args:
        value (str): ISO 8601 date or datetime token.

    Returns:
        ParsedIsoValue: Parsed date or datetime value.

    Raises:
        ValueError: If the token is not a supported ISO date or datetime.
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
    """Parse a strict ``YYYY-MM-DD`` date string.

    Args:
        value (str): ISO date token.

    Returns:
        _dt.date: Parsed date value.

    Raises:
        ValueError: If the token is not a valid ISO date.
    """
    raw = value.strip()
    if not raw:
        raise ValueError(_invalid_iso_message(value))
    try:
        parsed = time.strptime(raw, _DATE_FORMAT)
    except ValueError as exc:
        raise ValueError(_invalid_iso_message(value)) from exc
    return datetime.date(parsed.tm_year, parsed.tm_mon, parsed.tm_mday)


def datetime_fromisoformat(value: str) -> datetime.datetime:
    """Parse one ISO datetime string with Python 3.6-safe behavior.

    Args:
        value (str): ISO date or datetime token.

    Returns:
        _dt.datetime: Parsed datetime value. Date-only inputs are promoted to
            midnight.
    """
    parsed = parse_isoformat(value)
    if isinstance(parsed, datetime.datetime):
        return parsed
    return datetime.datetime.combine(parsed, datetime.time())


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_iso(value: str) -> str:
    """Normalize one ISO token for manual parsing.

    Args:
        value (str): Raw ISO token.

    Returns:
        str: ISO token with ``Z`` normalized to ``+00:00``.
    """
    if value.endswith('Z'):
        return value[:-1] + '+00:00'
    return value


def _split_iso_tz(value: str) -> Tuple[str, Optional[str]]:
    """Split an ISO token into base and optional timezone suffix.

    Args:
        value (str): Normalized ISO token.

    Returns:
        Tuple[str, Optional[str]]: Base token and timezone suffix when present.
    """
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
    """Normalize a compact timezone suffix to ``+HH:MM``.

    Args:
        value (str): Raw timezone suffix.

    Returns:
        str: Normalized timezone suffix.
    """
    if len(value) == _TZ_SUFFIX_LEN_COMPACT:
        return value[:3] + ':' + value[3:]
    return value


def _parse_tzinfo(value: Optional[str]) -> Optional[datetime.tzinfo]:
    """Parse one timezone suffix into ``tzinfo``.

    Args:
        value (Optional[str]): Optional ``+HH:MM`` or ``+HHMM`` suffix.

    Returns:
        Optional[_dt.tzinfo]: Parsed timezone when valid, otherwise ``None``.
    """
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
    """Parse optional fractional seconds into microseconds.

    Args:
        value (str): Datetime token without timezone suffix.
        expected (bool): Whether the active format requires fractional seconds.

    Returns:
        Optional[int]: Parsed microseconds, ``0`` when absent and allowed, or
            ``None`` when the token does not match the expected format.
    """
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
    """Parse one datetime candidate.

    Args:
        base (str): Datetime token without timezone suffix.
        tz_suffix (Optional[str]): Optional timezone suffix.
        fmt (str): Candidate datetime format.

    Returns:
        Optional[_dt.datetime]: Parsed datetime when the token matches the
            candidate format, otherwise ``None``.
    """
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
    parse_fmt = '%Y-%m-%d{0}%H:%M:%S'.format(separator)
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
    """Build a consistent ISO parsing error message.

    Args:
        value (str): Original user-provided token.

    Returns:
        str: Standardized parse error message.
    """
    return 'Invalid isoformat: {0!r}'.format(value)
