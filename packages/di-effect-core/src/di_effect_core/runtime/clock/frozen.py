"""Frozen runtime clock implementation.

Responsibility: Provide deterministic runtime time for tests, replay, and proof fixtures.
Usage: Inject ``FrozenClock`` into effect environments that require stable timestamps.
Boundary: No wall-clock IO, scheduling, sleeping, or mutable time advancement.
"""

# ============================================================================
# Imports
# ============================================================================

from datetime import UTC
from datetime import datetime

from attrs import frozen

# ============================================================================
# Public API
# ============================================================================


@frozen
class FrozenClock:
    """Deterministic clock for tests, replay, and proof fixtures."""

    wall_time: float = 0.0
    monotonic_time: float = 0.0

    def timestamp(self) -> float:
        """Return the configured wall-clock timestamp."""
        return float(self.wall_time)

    def monotonic(self) -> float:
        """Return the configured monotonic timestamp."""
        return float(self.monotonic_time)

    def utc_now(self) -> datetime:
        """Return the configured wall-clock timestamp as a UTC datetime."""
        return datetime.fromtimestamp(float(self.wall_time), UTC)
