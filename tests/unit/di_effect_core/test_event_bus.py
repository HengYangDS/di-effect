"""Tests for event bus contracts."""

# ============================================================================
# Imports
# ============================================================================

from typing import NoReturn

from di_effect_core.events.bus.hooks import HookEventBus
from di_effect_core.events.bus.noop import NoopEventBus
from di_effect_core.events.bus.protocol import EventBus
from di_effect_core.events.envelope import EventEnvelope
from di_effect_core.events.envelope import build_event
from di_effect_core.hooks.core import HookManager
from di_effect_core.hooks.core import hookimpl

# ============================================================================
# Tests
# ============================================================================


def test_noop_event_bus_accepts_event_without_transport() -> None:
    event = build_event("di.test.event", timestamp=1.0)
    bus = NoopEventBus()

    result = bus.publish(event)

    assert isinstance(bus, EventBus)
    assert result.is_success()
    assert result.unwrap() is event


def test_hook_event_bus_bridges_to_hook_manager() -> None:
    events = []

    class Plugin:
        @hookimpl
        def on_event(self, event: object) -> None:
            events.append(event)

    hooks = HookManager()
    hooks.register(Plugin())
    event = build_event("di.test.event", timestamp=2.0)
    bus = HookEventBus(hooks)

    result = bus.publish(event)

    assert isinstance(bus, EventBus)
    assert result.is_success()
    assert events == [event]


def test_hook_event_bus_returns_its_event_when_a_handler_raises() -> None:
    class Plugin:
        @hookimpl
        def on_event(self, event: EventEnvelope) -> NoReturn:
            _ = event
            raise OSError("handler unavailable")

    hooks = HookManager()
    hooks.register(Plugin())
    event = build_event("di.test.event", timestamp=3.0)

    result = HookEventBus(hooks).publish(event)

    assert result.is_success()
    assert result.unwrap() is event


def test_event_bus_protocol_rejects_an_object_that_cannot_publish() -> None:
    assert not isinstance(HookManager(), EventBus)
    assert not isinstance(object(), EventBus)
