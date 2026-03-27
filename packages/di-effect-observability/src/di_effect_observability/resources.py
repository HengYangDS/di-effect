"""System resource snapshots.

Responsibility: Collect CPU, memory, and disk snapshots for telemetry.
Usage: Use to enrich observability events.
Boundary: Does not emit telemetry.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import threading
from typing import Optional

from di_effect_core.exceptions.optional import DependencyError
from di_effect_core.optional.core import optional
from di_effect_core.optional.core import optional_available

# ============================================================================
# Dependency Guard
# ============================================================================

_PSUTIL = optional('psutil')

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'cpu_count',
    'memory_rss',
    'thread_count',
    'resource_snapshot',
]

# ============================================================================
# Public API
# ============================================================================


def cpu_count() -> int:
    """Return logical CPU count, using psutil when available.

    Returns:
        int: Logical CPU count for the current host.
    """
    if optional_available(_PSUTIL):
        try:
            psutil = _PSUTIL.require('cpu_count')
            count = psutil.cpu_count()
            if isinstance(count, int):
                return count
        except (AttributeError, DependencyError, OSError, RuntimeError, TypeError, ValueError):
            pass
    return os.cpu_count() or 0


def memory_rss() -> Optional[int]:
    """Return process RSS in bytes if available.

    Returns:
        Optional[int]: Resident set size in bytes, or None when unavailable.
    """
    if optional_available(_PSUTIL):
        try:
            psutil = _PSUTIL.require('memory_rss')
            process = psutil.Process(os.getpid())
            rss = process.memory_info().rss
            return rss if isinstance(rss, int) else None
        except (AttributeError, DependencyError, OSError, RuntimeError, TypeError, ValueError):
            return None
    return None


def thread_count() -> int:
    """Return active thread count.

    Returns:
        int: Active thread count for the current process.
    """
    return threading.active_count()


def resource_snapshot() -> dict:
    """Capture a lightweight snapshot of process resources.

    Returns:
        dict: Resource snapshot including PID, CPU count, thread count, and RSS.
    """
    return {
        'pid': os.getpid(),
        'cpu_count': cpu_count(),
        'thread_count': thread_count(),
        'rss_bytes': memory_rss(),
    }
