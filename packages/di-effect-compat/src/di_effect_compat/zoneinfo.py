"""Timezone compatibility helpers.

Responsibility: Provide ZoneInfo access so timezone handling stays version-safe.
Usage: Use when constructing timezone objects.
Boundary: No timezone database management.
"""

# ============================================================================
# Dependency Guard
# ============================================================================

try:
    from zoneinfo import ZoneInfo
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
