"""Event stream descriptor contracts.

Responsibility: Define machine-readable event stream descriptors for poll/ack consumers.
Usage: Use to expose durable or live event streams without each host inventing field shapes.
Boundary: Data contract only; no IO, transport implementation, or subscription runtime.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Mapping
from typing import MutableMapping
from typing import Optional

import di_effect_compat.runtime.attrs as attrs
from di_effect_core.normalize.projection.execution import project_mapping
from di_effect_core.normalize.projection.mapping import mapping_payload
from di_effect_core.normalize.projection.model import projection_fields
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.normalize.tokens.numbers import non_negative_int_token
from di_effect_core.normalize.tokens.text import text_token

# ============================================================================
# Types and Constants
# ============================================================================

_EVENT_STREAM_DESCRIPTOR_FIELDS = (
    *projection_fields(('name', 'role', 'kind', 'transport', 'delivery')),
    *projection_fields(
        ('path', 'ack_tool', 'ack_command', 'poll_tool', 'poll_command'),
        omit_empty=True,
    ),
)

# ============================================================================
# Public API
# ============================================================================


def apply_event_stream_poll_contract(
    payload: MutableMapping[str, object],
) -> MutableMapping[str, object]:
    """Expose the sync-state poll token and event-stream descriptor for host clients."""
    sync_state = mapping_payload(payload.get('sync_state'))
    sync_token = text_token(sync_state.get('token') or payload.get('token'))
    if sync_token and 'sync_token' not in payload:
        payload['sync_token'] = sync_token
    event_stream = mapping_payload(sync_state.get('event_stream'))
    if event_stream and 'event_stream' not in payload:
        payload['event_stream'] = event_stream
    return payload


@attrs.frozen(slots=True)
class EventStreamCursor:
    """Stable cursor for one event stream projection."""

    event_id: str = ''
    ts: str = ''
    count: int = 0

    def __attrs_post_init__(self) -> None:
        """Normalize cursor fields after construction."""
        object.__setattr__(self, 'event_id', text_token(self.event_id))
        object.__setattr__(self, 'ts', text_token(self.ts))
        object.__setattr__(self, 'count', non_negative_int_token(self.count))

    @classmethod
    def from_mapping(cls, value: Optional[Mapping[str, object]]) -> 'EventStreamCursor':
        """Build one normalized cursor from a mapping-like event marker."""
        marker = mapping_payload(value)
        return cls(
            event_id=text_token(marker.get('event_id')),
            ts=text_token(marker.get('ts')),
            count=non_negative_int_token(marker.get('count')),
        )

    def is_empty(self) -> bool:
        """Return whether this cursor carries no stream position."""
        return not self.event_id and not self.ts and not self.count

    def to_dict(self) -> Dict[str, object]:
        """Return the JSON-safe cursor mapping expected by host clients."""
        if self.is_empty():
            return {}
        return {
            'event_id': self.event_id,
            'ts': self.ts,
            'count': self.count,
        }


@attrs.frozen(slots=True)
class EventStreamDescriptor:
    """Machine-readable event stream contract for host clients."""

    name: str
    kind: str
    transport: str
    role: str = 'event-bus'
    delivery: str = 'poll-cursor'
    path: str = ''
    ack_tool: str = ''
    ack_command: str = ''
    poll_tool: str = ''
    poll_command: str = ''
    cursor: Optional[EventStreamCursor] = None

    def __attrs_post_init__(self) -> None:
        """Normalize descriptor fields after construction."""
        object.__setattr__(
            self,
            'name',
            normalize_non_empty_str(self.name, field='event stream name'),
        )
        object.__setattr__(
            self,
            'kind',
            normalize_non_empty_str(self.kind, field='event stream kind'),
        )
        object.__setattr__(
            self,
            'transport',
            normalize_non_empty_str(self.transport, field='event stream transport'),
        )
        object.__setattr__(
            self,
            'role',
            normalize_non_empty_str(self.role, field='event stream role'),
        )
        object.__setattr__(
            self,
            'delivery',
            normalize_non_empty_str(self.delivery, field='event stream delivery'),
        )
        object.__setattr__(self, 'path', text_token(self.path))
        object.__setattr__(self, 'ack_tool', text_token(self.ack_tool))
        object.__setattr__(self, 'ack_command', text_token(self.ack_command))
        object.__setattr__(self, 'poll_tool', text_token(self.poll_tool))
        object.__setattr__(self, 'poll_command', text_token(self.poll_command))

    def to_dict(
        self,
        *,
        latest_event: Optional[Mapping[str, object]] = None,
        cursor: Optional[EventStreamCursor] = None,
    ) -> Dict[str, object]:
        """Return the JSON-safe stream descriptor mapping."""
        payload = project_mapping(
            mapping_payload(attrs.asdict(self, recurse=False)),
            _EVENT_STREAM_DESCRIPTOR_FIELDS,
        )
        stream_cursor = cursor or self.cursor
        if stream_cursor is None and latest_event is not None:
            stream_cursor = EventStreamCursor.from_mapping(latest_event)
        cursor_payload = stream_cursor.to_dict() if stream_cursor is not None else {}
        if cursor_payload:
            payload['cursor'] = cursor_payload
        return payload
