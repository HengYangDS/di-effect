"""Event envelope helpers.

Responsibility: Define and build normalized event envelopes so inputs stay canonical.
Usage: Use to construct event payloads for hooks.
Boundary: No logging or transport backends.
"""

# ============================================================================
# Imports
# ============================================================================

import time
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_compat.attrs import field
from di_effect_compat.attrs import frozen
from di_effect_core.events.constants import EVENT_SCHEMA_VERSION
from di_effect_core.events.constants import SEVERITY_INFO
from di_effect_core.events.context import event_context_map

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'EventEnvelope',
    'build_event',
]

# ============================================================================
# Public API
# ============================================================================


@frozen
class EventEnvelope:
    """Standard event envelope for hooks.

    Attributes:
        name (str): Event name.
        timestamp (float): Event creation timestamp in seconds.
        schema_version (int): Schema version carried by the envelope.
        severity (str): Event severity label.
        payload (Mapping[str, object]): Event payload values.
        context (Mapping[str, object]): Bound context attached to the event.
        tags (Tuple[str, ...]): Normalized event tags.
    """

    name: str
    timestamp: float
    schema_version: int = EVENT_SCHEMA_VERSION
    severity: str = SEVERITY_INFO
    payload: Mapping[str, object] = field(factory=dict)
    context: Mapping[str, object] = field(factory=dict)
    tags: Tuple[str, ...] = field(factory=tuple)

    def to_dict(self) -> dict:
        """Serialize the envelope into a dictionary payload.

        Returns:
            dict: Mapping with envelope metadata and payload/context.
        """
        return {
            'name': self.name,
            'timestamp': self.timestamp,
            'schema_version': self.schema_version,
            'severity': self.severity,
            'payload': dict(self.payload),
            'context': dict(self.context),
            'tags': list(self.tags),
        }


def build_event(
    name: str,
    *,
    severity: str = SEVERITY_INFO,
    payload: Optional[Mapping[str, object]] = None,
    context: Optional[Mapping[str, object]] = None,
    tags: Optional[Sequence[str]] = None,
    timestamp: Optional[float] = None,
    schema_version: Optional[int] = None,
) -> EventEnvelope:
    """Build a normalized event envelope.

    Args:
        name (str): Event name.
        severity (str): Severity label.
        payload (Optional[Mapping[str, object]]): Optional payload mapping.
        context (Optional[Mapping[str, object]]): Optional context mapping to merge with bound context.
        tags (Optional[Sequence[str]]): Optional sequence of tags.
        timestamp (Optional[float]): Optional explicit timestamp in seconds.
        schema_version (Optional[int]): Optional schema version override.

    Returns:
        EventEnvelope: Event envelope with normalized payload and context.
    """
    merged_context = event_context_map(context)
    return EventEnvelope(
        name=name,
        timestamp=time.time() if timestamp is None else float(timestamp),
        schema_version=EVENT_SCHEMA_VERSION if schema_version is None else int(schema_version),
        severity=severity,
        payload=dict(payload or {}),
        context=merged_context,
        tags=tuple(tags or ()),
    )
