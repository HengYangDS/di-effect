"""Event envelope helpers.

Responsibility: Define and build normalized event envelopes so inputs stay canonical.
Usage: Use to construct event payloads for hooks.
Boundary: No logging or transport backends.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from collections.abc import Sequence

from attrs import field
from attrs import frozen

from di_effect_core.events.constants import EVENT_SCHEMA_VERSION
from di_effect_core.events.constants import SEVERITY_INFO
from di_effect_core.events.context import event_context_map
from di_effect_core.runtime.clock.system import system_clock

# ============================================================================
# Public API
# ============================================================================


@frozen
class EventEnvelope:
    """Standard event envelope for hooks."""

    name: str
    timestamp: float
    schema_version: int = EVENT_SCHEMA_VERSION
    severity: str = SEVERITY_INFO
    payload: Mapping[str, object] = field(factory=dict)
    context: Mapping[str, object] = field(factory=dict)
    tags: tuple[str, ...] = field(factory=tuple)

    def to_dict(self) -> dict:
        """Serialize the envelope into a dictionary payload."""
        return {
            "name": self.name,
            "timestamp": self.timestamp,
            "schema_version": self.schema_version,
            "severity": self.severity,
            "payload": dict(self.payload),
            "context": dict(self.context),
            "tags": list(self.tags),
        }


def build_event(
    name: str,
    *,
    severity: str = SEVERITY_INFO,
    payload: Mapping[str, object] | None = None,
    context: Mapping[str, object] | None = None,
    tags: Sequence[str] | None = None,
    timestamp: float | None = None,
    schema_version: int | None = None,
) -> EventEnvelope:
    """Build a normalized event envelope."""
    merged_context = event_context_map(context)
    return EventEnvelope(
        name=name,
        timestamp=system_clock().timestamp() if timestamp is None else float(timestamp),
        schema_version=EVENT_SCHEMA_VERSION if schema_version is None else int(schema_version),
        severity=severity,
        payload=dict(payload or {}),
        context=merged_context,
        tags=tuple(tags or ()),
    )
