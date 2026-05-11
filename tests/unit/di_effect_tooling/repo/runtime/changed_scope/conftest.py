"""Shared fixtures for changed-scope owner tests."""

# ============================================================================
# Imports
# ============================================================================

from typing import List

import pytest

import di_effect_tooling.repo.runtime.changed_scope.events as changed_scope_events
from di_effect_core.hooks.core import HookManager
from di_effect_core.hooks.core import hookimpl

# ============================================================================
# Fixtures
# ============================================================================


@pytest.fixture
def changed_scope_event_recorder(monkeypatch: pytest.MonkeyPatch) -> 'ChangedScopeEventRecorder':
    """Bind one local hook manager to the changed-scope event owner module."""
    hooks = HookManager()
    recorder = ChangedScopeEventRecorder()
    hooks.register(recorder)
    monkeypatch.setattr(changed_scope_events, 'get_global_hooks', lambda: hooks)
    return recorder


# ============================================================================
# Private Helpers
# ============================================================================


class ChangedScopeEventRecorder:
    """Collect changed-scope hook events for focused assertions."""

    def __init__(self) -> None:
        self.events: List[object] = []

    @hookimpl
    def on_event(self, event: object) -> None:
        self.events.append(event)
