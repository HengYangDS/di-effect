"""zoneinfo compatibility helpers to avoid version checks (Python 3.6+).

Usage:
    from di_effect_compat.zoneinfo import ZoneInfo
    from di_effect_compat.zoneinfo import available_timezones

Example:
    >>> tz = ZoneInfo('UTC')
    >>> _ = available_timezones()
"""

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'ZoneInfo',
    'available_timezones',
]

# ============================================================================
# Public API
# ============================================================================

try:
    from zoneinfo import ZoneInfo  # type: ignore[import-not-found]
    from zoneinfo import available_timezones  # type: ignore[import-not-found]
except ImportError:
    from backports.zoneinfo import ZoneInfo
    from backports.zoneinfo import available_timezones
