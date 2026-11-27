"""Tests for di_effect_test fixtures and HookRecorder."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.events.envelope import build_event
from di_effect_test.fixtures import HookRecorder

# ============================================================================
# Tests
# ============================================================================


def test_fixtures_smoke(
    hooks: object, registry: object, graph: object, injector: object, hook_recorder: object
) -> None:
    assert hooks is not None
    assert registry is not None
    assert graph is not None
    assert injector is not None
    assert isinstance(hook_recorder, HookRecorder)


def test_hook_recorder_collects_events() -> None:
    recorder = HookRecorder()
    recorder.on_event(build_event("di.resolve.start", payload={"dependency": "dep"}))
    recorder.on_event(build_event("di.resolve.end", payload={"dependency": "dep"}))
    recorder.on_event(build_event("di.resolve.error", payload={"dependency": "dep"}))
    recorder.on_event(build_event("di.computation.start", payload={"computation": "comp"}))
    recorder.on_event(build_event("di.computation.end", payload={"computation": "comp"}))
    recorder.on_event(build_event("di.scope.enter", payload={"scope": "session"}))
    recorder.on_event(build_event("di.scope.exit", payload={"scope": "session"}))
    recorder.on_event(build_event("di.optional.resolve", payload={"package": "name"}))

    assert [event.name for event in recorder.events] == [
        "di.resolve.start",
        "di.resolve.end",
        "di.resolve.error",
        "di.computation.start",
        "di.computation.end",
        "di.scope.enter",
        "di.scope.exit",
        "di.optional.resolve",
    ]
