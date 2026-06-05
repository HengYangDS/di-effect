"""Runtime clock protocol.

Responsibility: Define runtime time as an injected capability for effect environments.
Usage: Depend on ``Clock`` where runtime effects need wall-clock or monotonic time.
Boundary: No concrete time source, scheduling, sleeping, persistence, or provider-specific time.
"""

# ============================================================================
# Imports
# ============================================================================

from datetime import datetime
from typing import Protocol

# ============================================================================
# Public API
# ============================================================================


class Clock(Protocol):
    """Runtime time capability used by effect environments."""

    def timestamp(self) -> float:
        """Return wall-clock seconds since the Unix epoch."""
        ...

    def monotonic(self) -> float:
        """Return monotonic seconds for elapsed-time measurement."""
        ...

    def utc_now(self) -> datetime:
        """Return the current UTC datetime."""
        ...
