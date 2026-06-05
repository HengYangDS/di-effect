"""No-op event bus implementation.

Responsibility: Accept canonical event envelopes without transport side effects.
Usage: Use as the default event bus when a runtime path has no active event transport.
Boundary: No recording, hook forwarding, durable storage, telemetry SDKs, or Chronicle persistence.
"""

# ============================================================================
# Imports
# ============================================================================

from attrs import frozen

from di_effect_core.events.envelope import EventEnvelope
from di_effect_core.result.base import Result

# ============================================================================
# Public API
# ============================================================================


@frozen
class NoopEventBus:
    """Event bus that accepts events without transport side effects."""

    def publish(self, event: EventEnvelope) -> Result[Exception, EventEnvelope]:
        """Accept an event envelope without forwarding it."""
        return Result.success(event)
