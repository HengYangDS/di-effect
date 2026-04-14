"""Tests for di_effect_orchestration.events.core."""

# ============================================================================
# Imports
# ============================================================================

import datetime

import pytest
from pyrsistent import pmap

from di_effect_orchestration.events.core import Event
from di_effect_orchestration.events.core import InMemoryEventStore
from di_effect_orchestration.events.core import new_event

# ============================================================================
# Tests
# ============================================================================


def test_event_normalization_and_metadata():
    event = Event(
        event_id=' evt ',
        event_type=' type ',
        payload={'x': 1},
        metadata={'source': 'test'},
    )
    assert event.event_id == 'evt'
    assert event.event_type == 'type'
    assert event.metadata == pmap({'source': 'test'})


def test_event_payload_requires_mapping():
    with pytest.raises(TypeError):
        Event(event_id='id', event_type='type', payload=['x'])


def test_new_event_generates_defaults():
    event = new_event('type', {'x': 2})
    assert event.event_type == 'type'
    assert event.event_id
    assert isinstance(event.occurred_at, datetime.datetime)


def test_event_timezone_normalization():
    aware = datetime.datetime(2025, 1, 1, tzinfo=datetime.timezone.utc)
    event = Event(event_id='id', event_type='type', payload={'x': 1}, occurred_at=aware)
    assert event.occurred_at.tzinfo is None


def test_event_store_append_and_list():
    store = InMemoryEventStore()
    event_a = new_event('A', {'x': 1})
    event_b = new_event('B', {'x': 2})
    store.append(event_a)
    store.append(event_b)

    assert store.list_events() == (event_a, event_b)
    assert store.list_events('A') == (event_a,)


def test_event_store_get_event():
    store = InMemoryEventStore()
    event = new_event('type', {'x': 1})
    store.append(event)
    assert store.get_event(event.event_id) is event
    assert store.get_event('missing') is None


def test_event_store_replay():
    store = InMemoryEventStore()
    event = new_event('type', {'x': 1})
    store.append(event)
    assert store.replay('type') == (event,)
