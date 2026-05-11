"""Event replay helpers.

Responsibility: Provide lightweight in-memory replay and storage semantics for orchestration.
Usage: Import when testing or prototyping evented orchestration flows.
Boundary: No external transport or persistence adapters.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_contracts.events import Event
from di_effect_core.normalize.strings import normalize_non_empty_str

# ============================================================================
# Public API
# ============================================================================


class InMemoryEventStore:
    """In-memory event store for testing and prototypes."""

    def __init__(self) -> None:
        """Initialize an empty event buffer."""
        self._events: List[Event] = []

    def append(self, event: Event) -> None:
        """Append an event to the store."""
        self._events.append(event)

    def list_events(self, event_type: Optional[str] = None) -> Tuple[Event, ...]:
        """List stored events."""
        if event_type is None:
            return tuple(self._events)
        normalized = normalize_non_empty_str(event_type, field='event_type')
        return tuple(event for event in self._events if event.event_type == normalized)

    def get_event(self, event_id: str) -> Optional[Event]:
        """Get an event by id."""
        normalized = normalize_non_empty_str(event_id, field='event_id')
        for event in self._events:
            if event.event_id == normalized:
                return event
        return None

    def replay(self, event_type: Optional[str] = None) -> Sequence[Event]:
        """Return a sequence of events for replay."""
        return self.list_events(event_type=event_type)
