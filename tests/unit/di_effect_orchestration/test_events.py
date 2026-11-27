"""Tests for di_effect_orchestration.runtime.events."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_adapters.messaging.events import new_event
from di_effect_orchestration.runtime.events import InMemoryEventStore

# ============================================================================
# Tests
# ============================================================================


def test_event_store_append_and_list() -> None:
    store = InMemoryEventStore()
    event_a = new_event("A", {"x": 1})
    event_b = new_event("B", {"x": 2})
    store.append(event_a)
    store.append(event_b)

    assert store.list_events() == (event_a, event_b)
    assert store.list_events("A") == (event_a,)


def test_event_store_get_event() -> None:
    store = InMemoryEventStore()
    event = new_event("type", {"x": 1})
    store.append(event)
    assert store.get_event(event.event_id) is event
    assert store.get_event("missing") is None


def test_event_store_replay() -> None:
    store = InMemoryEventStore()
    event = new_event("type", {"x": 1})
    store.append(event)
    assert store.replay("type") == (event,)
