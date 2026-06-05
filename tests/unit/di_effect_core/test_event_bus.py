"""Tests for event bus contracts."""

# ============================================================================
# Imports
# ============================================================================

from typing import NoReturn

from di_effect_core.events.bus.hooks import HookEventBus
from di_effect_core.events.bus.noop import NoopEventBus
from di_effect_core.events.envelope import EventEnvelope
from di_effect_core.events.envelope import build_event
from di_effect_core.hooks.core import HookManager
from di_effect_core.hooks.core import hookimpl

# ============================================================================
# Tests
# ============================================================================


def test_noop_event_bus_accepts_event_without_transport() -> None:
    event = build_event('di.test.event', timestamp=1.0)

    result = NoopEventBus().publish(event)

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
    event = build_event('di.test.event', timestamp=2.0)

    result = HookEventBus(hooks).publish(event)

    assert result.is_success()
    assert events == [event]


def test_hook_event_bus_returns_failure_when_transport_raises() -> None:
    class BrokenHooks(HookManager):
        def emit_event(self, event: EventEnvelope) -> NoReturn:
            _ = event
            raise RuntimeError('transport unavailable')

    result = HookEventBus(BrokenHooks()).publish(build_event('di.test.event', timestamp=3.0))
    error = result.fold(lambda failure: failure, lambda _event: None)

    assert result.is_failure()
    assert isinstance(error, RuntimeError)
