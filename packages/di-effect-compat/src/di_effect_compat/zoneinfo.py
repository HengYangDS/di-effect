"""Zoneinfo compatibility helpers (Python 3.6-3.13)."""

# ============================================================================
# Compatibility
# ============================================================================

try:
    from zoneinfo import ZoneInfo  # type: ignore[import]
    from zoneinfo import available_timezones
except ImportError:
    from backports.zoneinfo import ZoneInfo
    from backports.zoneinfo import available_timezones

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'ZoneInfo',
    'available_timezones',
]
