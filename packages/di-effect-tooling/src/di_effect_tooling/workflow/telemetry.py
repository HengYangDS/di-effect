"""Telemetry parsing helpers for workflow scripts.

Responsibility: Provide shared timestamp and numeric parsing utilities.
Usage: Reuse in maintenance/run scripts to avoid duplicated coercion helpers.
Boundary: Pure parsing/clamping logic with no file or process side effects.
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
    'clamp_float',
    'parse_float',
    'parse_float_or_default',
    'parse_int',
    'parse_int_or_default',
    'parse_utc_timestamp',
]

# ============================================================================
# Public API
# ============================================================================


def parse_utc_timestamp(raw: str) -> Optional[datetime]:
    """Parse an ISO8601/UTC timestamp and normalize to UTC.

    Args:
        raw (str): Timestamp text.

    Returns:
        Optional[datetime]: UTC-aware datetime value, or ``None`` when invalid.
    """
    value = raw.strip()
    if not value:
        return None
    try:
        if value.endswith('Z'):
            return datetime.strptime(value, '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=timezone.utc)
        parsed = datetime_fromisoformat(value)
        if parsed.tzinfo is None:
            return parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc)
    except ValueError:
        return None


def parse_float(raw: object) -> Optional[float]:
    """Parse a floating-point value safely.

    Args:
        raw (object): Raw value to parse.

    Returns:
        Optional[float]: Parsed float, or ``None`` when coercion fails.
    """
    if not isinstance(raw, (int, float, str, bytes, bytearray)):
        return None
    try:
        return float(raw)
    except ValueError:
        return None


def parse_float_or_default(raw: object, *, default: float) -> float:
    """Parse a float with explicit fallback.

    Args:
        raw (object): Raw value to parse.
        default (float): Fallback value when coercion fails.

    Returns:
        float: Parsed float or fallback value.
    """
    parsed = parse_float(raw)
    return parsed if parsed is not None else default


def parse_int(raw: object) -> Optional[int]:
    """Parse an integer value safely.

    Args:
        raw (object): Raw value to parse.

    Returns:
        Optional[int]: Parsed integer, or ``None`` when coercion fails.
    """
    if not isinstance(raw, (int, float, str, bytes, bytearray)):
        return None
    try:
        return int(raw)
    except (OverflowError, ValueError):
        return None


def parse_int_or_default(raw: object, *, default: int) -> int:
    """Parse an integer with explicit fallback.

    Args:
        raw (object): Raw value to parse.
        default (int): Fallback value when coercion fails.

    Returns:
        int: Parsed integer or fallback value.
    """
    parsed = parse_int(raw)
    return parsed if parsed is not None else default


def clamp_float(value: float, minimum: float, maximum: float) -> float:
    """Clamp a value to the inclusive range ``[minimum, maximum]``.

    Args:
        value (float): Raw input value.
        minimum (float): Inclusive lower bound.
        maximum (float): Inclusive upper bound.

    Returns:
        float: Clamped value.
    """
    if value < minimum:
        return minimum
    if value > maximum:
        return maximum
    return value
