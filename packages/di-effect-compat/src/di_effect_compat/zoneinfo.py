"""Zoneinfo compatibility helpers (Python 3.6-3.13)."""

try:
    from zoneinfo import ZoneInfo
    from zoneinfo import available_timezones
except ImportError:
    from backports.zoneinfo import ZoneInfo
    from backports.zoneinfo import available_timezones

__all__ = [
    'ZoneInfo',
    'available_timezones',
]
