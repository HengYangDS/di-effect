"""Tests that every scope-enter event has its exit event."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterator
from contextlib import contextmanager

import pytest

from di_effect_core.events.envelope import EventEnvelope
from di_effect_core.hooks.core import HookManager
from di_effect_core.hooks.core import hookimpl
from di_effect_core.injector.scopes import scope_context_base
from di_effect_core.scope.context import ScopeContext

# ============================================================================
# Private Helpers
# ============================================================================


class Recorder:
    def __init__(self) -> None:
        self.names: list[str] = []

    @hookimpl
    def on_event(self, event: EventEnvelope) -> None:
        self.names.append(event.name)


def _hooks() -> tuple[HookManager, Recorder]:
    hooks = HookManager()
    recorder = Recorder()
    hooks.register(recorder)
    return hooks, recorder


def _scope(hooks: HookManager, enter_scope: object) -> object:
    return scope_context_base(
        hooks,
        1,
        1,
        scope_name="request",
        enter_scope=enter_scope,
        backend_info={},
        bindings={},
    )


# ============================================================================
# Tests
# ============================================================================


def test_a_scope_that_fails_to_enter_emits_neither_event() -> None:
    hooks, recorder = _hooks()

    @contextmanager
    def failing(**_bindings: object) -> Iterator[object]:
        raise RuntimeError("entry failed")
        yield  # pragma: no cover - the generator raises before it yields

    with pytest.raises(RuntimeError, match="entry failed"), _scope(hooks, failing):
        pass  # pragma: no cover - the scope never enters

    assert recorder.names == []


def test_an_entered_scope_emits_enter_and_exit_also_when_its_body_fails() -> None:
    hooks, recorder = _hooks()

    @contextmanager
    def entered(**_bindings: object) -> Iterator[ScopeContext]:
        yield ScopeContext()

    with pytest.raises(ValueError, match="body failed"), _scope(hooks, entered):
        raise ValueError("body failed")

    assert recorder.names == ["di.scope.enter", "di.scope.exit"]
