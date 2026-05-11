"""Tests for di_effect_tooling.repo.task_worktree.handoff.scope."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.task_worktree.handoff.scope as module

# ============================================================================
# Tests
# ============================================================================


def test_collect_dirty_worktree_scope_combines_tracked_and_untracked(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    payloads = {
        ('diff', '--binary', '--cached', '--'): 'stage-patch',
        ('diff', '--binary', '--'): 'work-patch',
        ('diff', '--name-only', '--find-renames', '--cached', '--'): 'a.py\nb.py\n',
        ('diff', '--name-only', '--find-renames', '--'): 'b.py\nc.py\n',
        ('ls-files', '--others', '--exclude-standard', '--'): 'notes.txt\n',
    }
    monkeypatch.setattr(module, '_git_text', lambda _root, args: payloads[tuple(args)])

    result = module.collect_dirty_worktree_scope(tmp_path)

    assert result.staged_patch == 'stage-patch'
    assert result.unstaged_patch == 'work-patch'
    assert result.tracked_paths == ('a.py', 'b.py', 'c.py')
    assert result.untracked_paths == ('notes.txt',)
    assert result.has_changes is True
