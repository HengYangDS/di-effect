"""Tests for event stream descriptor contracts."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.events.stream.descriptor import EventStreamCursor
from di_effect_core.events.stream.descriptor import EventStreamDescriptor
from di_effect_core.events.stream.descriptor import apply_event_stream_poll_contract

# ============================================================================
# Tests
# ============================================================================


def test_event_stream_descriptor_projects_poll_ack_contract() -> None:
    descriptor = EventStreamDescriptor(
        name=' control-plane-chronicle ',
        kind=' durable-event-log ',
        transport=' chronicle-jsonl ',
        path=' var/system/chronicle.jsonl ',
        ack_tool=' control_plane_observe ',
        poll_tool=' control_plane_sync_state ',
    )

    payload = descriptor.to_dict(
        latest_event={
            'event_id': 'evt-1',
            'ts': '2026-04-21T10:05:00Z',
            'count': '3',
        },
    )

    assert payload == {
        'name': 'control-plane-chronicle',
        'role': 'event-bus',
        'kind': 'durable-event-log',
        'transport': 'chronicle-jsonl',
        'delivery': 'poll-cursor',
        'path': 'var/system/chronicle.jsonl',
        'ack_tool': 'control_plane_observe',
        'poll_tool': 'control_plane_sync_state',
        'cursor': {
            'event_id': 'evt-1',
            'ts': '2026-04-21T10:05:00Z',
            'count': 3,
        },
    }


def test_event_stream_cursor_omits_empty_marker() -> None:
    payload = EventStreamDescriptor(
        name='local-hooks',
        kind='best-effort-hook',
        transport='in-process',
        cursor=EventStreamCursor.from_mapping({'count': -1}),
    ).to_dict()

    assert payload == {
        'name': 'local-hooks',
        'role': 'event-bus',
        'kind': 'best-effort-hook',
        'transport': 'in-process',
        'delivery': 'poll-cursor',
    }


def test_event_stream_descriptor_accepts_explicit_cursor_projection() -> None:
    payload = EventStreamDescriptor(
        name='runtime-events',
        kind='durable-event-log',
        transport='jsonl',
    ).to_dict(
        cursor=EventStreamCursor(
            event_id='evt-2',
            ts='2026-04-21T10:06:00Z',
            count=4,
        )
    )

    assert payload == {
        'name': 'runtime-events',
        'role': 'event-bus',
        'kind': 'durable-event-log',
        'transport': 'jsonl',
        'delivery': 'poll-cursor',
        'cursor': {
            'event_id': 'evt-2',
            'ts': '2026-04-21T10:06:00Z',
            'count': 4,
        },
    }


def test_event_stream_poll_contract_promotes_nested_sync_state() -> None:
    payload = {
        'token': 'poll-1',
        'sync_state': {
            'token': ' sync-1 ',
            'event_stream': {
                'name': 'control-plane-chronicle',
                'role': 'event-bus',
            },
        },
    }

    result = apply_event_stream_poll_contract(payload)

    assert result is payload
    assert payload['sync_token'] == 'sync-1'
    assert payload['event_stream'] == {
        'name': 'control-plane-chronicle',
        'role': 'event-bus',
    }


def test_event_stream_poll_contract_preserves_explicit_surface_fields() -> None:
    payload = {
        'token': 'poll-1',
        'sync_token': 'explicit-token',
        'event_stream': {'name': 'explicit-stream'},
        'sync_state': {
            'token': 'sync-1',
            'event_stream': {'name': 'nested-stream'},
        },
    }

    apply_event_stream_poll_contract(payload)

    assert payload['sync_token'] == 'explicit-token'
    assert payload['event_stream'] == {'name': 'explicit-stream'}
