"""Workflow coercion helpers.

Responsibility: Provide shared timestamp and numeric parsing utilities.
Usage: Reuse in maintenance/run scripts to avoid duplicated coercion helpers.
Boundary: Pure parsing/clamping logic with no file or process side effects.
"""

# ============================================================================
# Imports
# ============================================================================

from datetime import UTC
from datetime import datetime

from di_effect_foundation.stdlib.datetime import datetime_fromisoformat

# ============================================================================
# Public API
# ============================================================================


def parse_utc_timestamp(raw: str) -> datetime | None:
    """Parse an ISO8601/UTC timestamp and normalize to UTC."""
    value = raw.strip()
    if not value:
        return None
    try:
        if value.endswith('Z'):
            return datetime.strptime(value, '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=UTC)
        parsed = datetime_fromisoformat(value)
        if parsed.tzinfo is None:
            return parsed.replace(tzinfo=UTC)
        return parsed.astimezone(UTC)
    except ValueError:
        return None


def parse_float(raw: object) -> float | None:
    """Parse a floating-point value safely."""
    if not isinstance(raw, (int, float, str, bytes, bytearray)):
        return None
    try:
        return float(raw)
    except ValueError:
        return None


def parse_float_or_default(raw: object, *, default: float) -> float:
    """Parse a float with explicit fallback."""
    parsed = parse_float(raw)
    return parsed if parsed is not None else default


def parse_int(raw: object) -> int | None:
    """Parse an integer value safely."""
    if not isinstance(raw, (int, float, str, bytes, bytearray)):
        return None
    try:
        return int(raw)
    except (OverflowError, ValueError):
        return None


def parse_int_or_default(raw: object, *, default: int) -> int:
    """Parse an integer with explicit fallback."""
    parsed = parse_int(raw)
    return parsed if parsed is not None else default


def clamp_float(value: float, minimum: float, maximum: float) -> float:
    """Clamp a value to the inclusive range ``[minimum, maximum]``."""
    if value < minimum:
        return minimum
    if value > maximum:
        return maximum
    return value
