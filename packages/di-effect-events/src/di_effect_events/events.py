"""Event sourcing primitives.

Responsibility: Define event records, aggregates, and snapshot helpers.
Usage: Use to model event-sourced workflows.
Boundary: Does not provide persistence backends.
"""

# ============================================================================
# Imports
# ============================================================================

import datetime
import uuid
from typing import Any
from typing import List
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_compat.attrs import field
from di_effect_compat.attrs import frozen
from di_effect_core.collections.pmap import PMap
from di_effect_core.collections.pmap import pmap
from di_effect_core.collections.pmap import to_pmap
from di_effect_core.normalize.strings import normalize_non_empty_str

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'Event',
    'new_event',
    'InMemoryEventStore',
]

# ============================================================================
# Public API
# ============================================================================


@frozen
class Event:
    """Event envelope for event sourcing.

    Attributes:
        event_id (str): Stored event id.
        event_type (str): Stored event type.
        payload (Mapping[str, Any]): Stored payload.
        metadata (PMap[str, object]): Stored metadata.
        occurred_at (datetime.datetime): Stored occurred at.
    """

    event_id: str
    event_type: str
    payload: Mapping[str, Any]
    metadata: PMap[str, object] = field(factory=pmap, converter=to_pmap)
    occurred_at: datetime.datetime = field(
        factory=lambda: datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None),
    )

    def __attrs_post_init__(self) -> None:
        """Normalize identifiers and validate payload types.

        Raises:
            TypeError: Raised when the operation fails.
        """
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
    metadata: Optional[Mapping[str, object]] = None,
    event_id: Optional[str] = None,
    occurred_at: Optional[datetime.datetime] = None,
) -> Event:
    """Create a new normalized event.

    Args:
        event_type (str): Input event type.
        payload (Mapping[str, Any]): Input payload.
        metadata (Optional[Mapping[str, object]]): Metadata mapping.
        event_id (Optional[str]): Input event id.
        occurred_at (Optional[datetime.datetime]): Input occurred at.

    Returns:
        Event: Computed result.
    """
    identifier = event_id or uuid.uuid4().hex
    timestamp = occurred_at or datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)
    return Event(
        event_id=identifier,
        event_type=event_type,
        payload=dict(payload),
        metadata=metadata,
        occurred_at=timestamp,
    )


class InMemoryEventStore:
    """In-memory event store for testing and prototypes."""

    def __init__(self) -> None:
        """Initialize an empty event buffer."""
        self._events: List[Event] = []

    def append(self, event: Event) -> None:
        """Append an event to the store.

        Args:
            event (Event): Event to record.
        """
        self._events.append(event)

    def list_events(self, event_type: Optional[str] = None) -> Tuple[Event, ...]:
        """List stored events.

        Args:
            event_type (Optional[str]): Optional event type filter.

        Returns:
            Tuple[Event, ...]: Tuple of stored events.
        """
        if event_type is None:
            return tuple(self._events)
        normalized = normalize_non_empty_str(event_type, field='event_type')
        return tuple(event for event in self._events if event.event_type == normalized)

    def get_event(self, event_id: str) -> Optional[Event]:
        """Get an event by id.

        Args:
            event_id (str): Event identifier to look up.

        Returns:
            Optional[Event]: Matching event or `None` if not found.
        """
        normalized = normalize_non_empty_str(event_id, field='event_id')
        for event in self._events:
            if event.event_id == normalized:
                return event
        return None

    def replay(self, event_type: Optional[str] = None) -> Sequence[Event]:
        """Return a sequence of events for replay.

        Args:
            event_type (Optional[str]): Optional event type filter.

        Returns:
            Sequence[Event]: Sequence of events.
        """
        return self.list_events(event_type=event_type)
