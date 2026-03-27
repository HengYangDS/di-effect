"""Timezone compatibility helpers.

Responsibility: Provide ZoneInfo access so timezone handling stays version-safe.
Usage: Use when constructing timezone objects.
Boundary: No timezone database management.
"""

from typing import Any
from typing import cast

# ============================================================================
# Dependency Guard
# ============================================================================

try:
    zoneinfo_module = cast(Any, __import__('zoneinfo'))
except ImportError:
    try:
        zoneinfo_module = cast(
            Any,
            __import__('backports.zoneinfo', fromlist=['ZoneInfo', 'available_timezones']),
        )
    except ImportError as exc:
        raise ImportError('backports.zoneinfo is required on Python < 3.9') from exc

ZoneInfo = zoneinfo_module.ZoneInfo
available_timezones = zoneinfo_module.available_timezones

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'ZoneInfo',
    'available_timezones',
]
