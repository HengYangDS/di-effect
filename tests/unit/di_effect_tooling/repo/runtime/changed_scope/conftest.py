"""Shared fixtures for changed-scope owner tests."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_tooling.repo.runtime.changed_scope.events as changed_scope_events
from di_effect_core.hooks.core import HookManager
from tests._changed_scope_event_recorder import ChangedScopeEventRecorder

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
