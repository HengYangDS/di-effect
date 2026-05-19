"""Event envelope contracts.

Responsibility: Define normalized event envelopes shared across packages.
Usage: Import when declaring or validating event payloads.
Boundary: No storage, transport, or replay behavior.
"""

# ============================================================================
# Imports
# ============================================================================

import datetime
import uuid
from collections.abc import Mapping
from typing import Any

from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_foundation.runtime.attrs import field
from di_effect_foundation.runtime.attrs import frozen
from di_effect_foundation.runtime.map_backend import MapBackend
from di_effect_foundation.runtime.map_backend import map_backend

# ============================================================================
# Public API
# ============================================================================


@frozen
class Event:
    """Event envelope for normalized event exchange."""

    event_id: str
    event_type: str
    payload: Mapping[str, Any]
    metadata: 'MapBackend' = field(factory=map_backend, converter=map_backend)
    occurred_at: datetime.datetime = field(
        factory=lambda: datetime.datetime.now(datetime.UTC).replace(tzinfo=None),
    )

    def __attrs_post_init__(self) -> None:
        """Normalize identifiers and validate payload types."""
        event_id = normalize_non_empty_str(self.event_id, field='event_id')
        event_type = normalize_non_empty_str(self.event_type, field='event_type')
        object.__setattr__(self, 'event_id', event_id)
        object.__setattr__(self, 'event_type', event_type)
        if not isinstance(self.payload, Mapping):
            raise TypeError('payload must be a mapping')
        if self.occurred_at.tzinfo is not None:
            object.__setattr__(self, 'occurred_at', self.occurred_at.replace(tzinfo=None))


def new_event(
    event_type: str,
    payload: Mapping[str, Any],
    *,
    metadata: Mapping[str, object] | None = None,
    event_id: str | None = None,
    occurred_at: datetime.datetime | None = None,
) -> Event:
    """Create a normalized event envelope."""
    identifier = event_id or uuid.uuid4().hex
    timestamp = occurred_at or datetime.datetime.now(datetime.UTC).replace(tzinfo=None)
    return Event(
        event_id=identifier,
        event_type=event_type,
        payload=dict(payload),
        metadata=metadata,
        occurred_at=timestamp,
    )
