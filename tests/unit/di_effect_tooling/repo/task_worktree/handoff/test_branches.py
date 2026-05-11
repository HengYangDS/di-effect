"""Tests for di_effect_tooling.repo.task_worktree.handoff.branches."""

# ============================================================================
# Imports
# ============================================================================

from datetime import datetime
from datetime import timezone

import pytest

import di_effect_tooling.repo.task_worktree.handoff.branches as module

# ============================================================================
# Tests
# ============================================================================


def test_resolve_task_worktree_handoff_branch_collapses_existing_handoff_suffixes(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class _FixedDateTime:
        @staticmethod
        def now(_tz: object) -> object:
            return datetime(2026, 4, 1, 15, 1, 2, tzinfo=timezone.utc)

    monkeypatch.setattr(module, 'datetime', _FixedDateTime)

    result = module.resolve_task_worktree_handoff_branch(
        source_branch='task/demo-handoff-20260401-140000-handoff-20260401-141500',
        requested=None,
    )

    assert result == 'task/demo-handoff-20260401-150102'
