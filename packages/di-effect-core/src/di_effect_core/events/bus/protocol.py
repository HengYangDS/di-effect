"""Event bus protocol.

Responsibility: Define canonical event publication as an injected runtime capability.
Usage: Depend on ``EventBus`` in effect environments that publish event envelopes.
Boundary: No transport implementation, durable storage, telemetry SDKs, or Chronicle persistence.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Protocol
from typing import runtime_checkable

from di_effect_core.events.envelope import EventEnvelope
from di_effect_core.result.base import Result

# ============================================================================
# Public API
# ============================================================================


@runtime_checkable
class EventBus(Protocol):
    """Runtime event publication capability."""

    def publish(self, event: EventEnvelope) -> Result[Exception, EventEnvelope]:
        """Publish one event envelope and return the accepted envelope."""
        ...
