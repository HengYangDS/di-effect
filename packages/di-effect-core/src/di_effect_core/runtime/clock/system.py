"""System runtime clock implementation.

Responsibility: Bridge runtime clock operations to Python's local process time source.
Usage: Use ``system_clock`` as the default clock at process and adapter boundaries.
Boundary: No scheduling, sleeping, persistence, mutable time, or provider-specific time services.
"""

# ============================================================================
# Imports
# ============================================================================

import time
from datetime import UTC
from datetime import datetime

from attrs import frozen

from di_effect_core.runtime.clock.protocol import Clock

# ============================================================================
# Public API
# ============================================================================


@frozen
class SystemClock:
    """Clock backed by the local Python runtime."""

    def timestamp(self) -> float:
        """Return wall-clock seconds since the Unix epoch."""
        return time.time()

    def monotonic(self) -> float:
        """Return monotonic seconds for elapsed-time measurement."""
        return time.monotonic()

    def utc_now(self) -> datetime:
        """Return the current UTC datetime."""
        return datetime.now(UTC)


def system_clock() -> Clock:
    """Return the process-wide system clock capability."""
    return _SYSTEM_CLOCK


# ============================================================================
# Module State
# ============================================================================

_SYSTEM_CLOCK = SystemClock()
