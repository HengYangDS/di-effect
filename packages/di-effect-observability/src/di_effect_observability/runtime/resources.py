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
from contextlib import suppress
from typing import Optional

from di_effect_core.exceptions.resolution.optional import DependencyError
from di_effect_core.optional.core import optional_available
from di_effect_observability.runtime.integrations.dependencies import (
    observability_optional_dependency,
)
from di_effect_observability.runtime.integrations.registry import DEPENDENCY_PSUTIL

# ============================================================================
# Types and Constants
# ============================================================================

_PSUTIL = observability_optional_dependency(DEPENDENCY_PSUTIL)

# ============================================================================
# Public API
# ============================================================================


def cpu_count() -> int:
    """Return logical CPU count, using psutil when available."""
    if optional_available(_PSUTIL):
        with suppress(
            AttributeError, DependencyError, OSError, RuntimeError, TypeError, ValueError
        ):
            psutil = _PSUTIL.require('cpu_count')
            count = psutil.cpu_count()
            if isinstance(count, int):
                return count
    return os.cpu_count() or 0


def memory_rss() -> Optional[int]:
    """Return process RSS in bytes if available."""
    if optional_available(_PSUTIL):
        try:
            psutil = _PSUTIL.require('memory_rss')
            process = psutil.Process(os.getpid())
            rss = process.memory_info().rss
            return rss if isinstance(rss, int) else None
        except (AttributeError, DependencyError, OSError, RuntimeError, TypeError, ValueError):
            return None
    return None


def resource_snapshot() -> dict:
    """Capture a lightweight snapshot of process resources."""
    return {
        'pid': os.getpid(),
        'cpu_count': cpu_count(),
        'thread_count': threading.active_count(),
        'rss_bytes': memory_rss(),
    }
