"""Hook-backed event bus implementation.

Responsibility: Bridge canonical event bus publication to the existing hook manager transport.
Usage: Use when a runtime environment should publish events through registered hook plugins.
Boundary: No plugin discovery, durable storage, telemetry SDKs, or Chronicle persistence.
"""

# ============================================================================
# Imports
# ============================================================================

from attrs import frozen

from di_effect_core.events.envelope import EventEnvelope
from di_effect_core.hooks.core import HookManager
from di_effect_core.result.base import Result

# ============================================================================
# Public API
# ============================================================================


@frozen
class HookEventBus:
    """Event bus bridge over the existing hook manager transport."""

    hooks: HookManager

    def publish(self, event: EventEnvelope) -> Result[Exception, EventEnvelope]:
        """Publish an event envelope through the configured hook manager."""
        try:
            self.hooks.emit_event(event)
        except Exception as exc:  # noqa: BLE001
            return Result.failure(exc)
        return Result.success(event)
