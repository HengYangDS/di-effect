"""Timezone compatibility helpers.

Responsibility: Provide ZoneInfo access across Python versions.
Usage: Use when constructing timezone objects.
Boundary: No timezone database management.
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
    from zoneinfo import ZoneInfo
    from zoneinfo import available_timezones
except ImportError:
    from backports.zoneinfo import ZoneInfo
    from backports.zoneinfo import available_timezones
