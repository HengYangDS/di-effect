"""Event payload helpers for messaging adapters.

Responsibility: Normalize event payload structures into transport-safe JSON data.
Usage: Import when messaging adapters serialize or persist event envelopes.
Boundary: No Kafka/Postgres dependency loading or adapter orchestration.
"""

# ============================================================================
# Imports
# ============================================================================

from __future__ import annotations

import json
from collections.abc import Mapping
from collections.abc import Mapping as MappingABC
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from di_effect_adapters.messaging.events import Event
    from di_effect_core.runtime.maps.backend import MapBackend

# ============================================================================
# Public API
# ============================================================================


def event_to_dict(event: Event) -> Mapping[str, object]:
    """Return an event payload as a plain mapping."""
    return {
        "event_id": event.event_id,
        "event_type": event.event_type,
        "payload": mapping_to_dict(event.payload),
        "metadata": mapping_to_dict(event.metadata),
        "occurred_at": event.occurred_at.isoformat(),
    }


def mapping_to_dict(value: Mapping[str, object] | MapBackend) -> dict:
    """Return a plain dict from Mapping or MapBackend."""
    if isinstance(value, MappingABC):
        return dict(value)
    return value.to_dict()


def serialize_event(event: Event) -> bytes:
    """Serialize an event for transport."""
    data = json.dumps(event_to_dict(event), sort_keys=True)
    return data.encode("utf-8")
