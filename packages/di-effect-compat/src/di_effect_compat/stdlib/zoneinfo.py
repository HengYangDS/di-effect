"""Timezone compatibility helpers.

Responsibility: Provide ZoneInfo access so timezone handling stays version-safe.
Usage: Use when constructing timezone objects.
Boundary: No timezone database management.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from typing import Any

# ============================================================================
# Types and Constants
# ============================================================================

ZoneInfo: Any
available_timezones: Any
try:
    _zoneinfo_runtime = __import__('zoneinfo')
except ImportError:
    try:
        _backports_zoneinfo = sys.modules.get('backports.zoneinfo')
        if _backports_zoneinfo is None:
            _backports_zoneinfo = __import__('backports.zoneinfo', fromlist=('ZoneInfo',))
    except ImportError as exc:
        raise ImportError('backports.zoneinfo is required on Python < 3.9') from exc
    _zoneinfo_runtime = _backports_zoneinfo
globals()['ZoneInfo'] = _zoneinfo_runtime.ZoneInfo
globals()['available_timezones'] = _zoneinfo_runtime.available_timezones
