"""Tests for di_effect_adapters.messaging.events."""

# ============================================================================
# Imports
# ============================================================================

import datetime as dt

import pytest

from di_effect_adapters.messaging.events import Event
from di_effect_adapters.messaging.events import new_event
from di_effect_core.runtime.maps.backend import map_backend

# ============================================================================
# Tests
# ============================================================================


def test_event_normalization_and_metadata() -> None:
    event = Event(
        event_id=" evt ",
        event_type=" type ",
        payload={"x": 1},
        metadata={"source": "test"},
    )
    assert event.event_id == "evt"
    assert event.event_type == "type"
    assert event.metadata == map_backend({"source": "test"})


def test_event_payload_requires_mapping() -> None:
    with pytest.raises(TypeError):
        Event(event_id="id", event_type="type", payload=["x"])


def test_new_event_generates_defaults() -> None:
    event = new_event("type", {"x": 2})
    assert event.event_type == "type"
    assert event.event_id
    assert isinstance(event.occurred_at, dt.datetime)


def test_event_timezone_normalization() -> None:
    aware = dt.datetime(2025, 1, 1, tzinfo=dt.UTC)
    event = Event(event_id="id", event_type="type", payload={"x": 1}, occurred_at=aware)
    assert event.occurred_at.tzinfo is None
