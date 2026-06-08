"""Tests for di_effect_tooling.repo.task_worktree.linked_checkout.paths."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.task_worktree.linked_checkout.paths as module
from di_effect_tooling.repo.task_worktree.primary.status import WorktreeInfo

# ============================================================================
# Tests
# ============================================================================


def test_same_path_accepts_equivalent_paths(tmp_path: Path) -> None:
    target = tmp_path / 'worktree'
    target.mkdir()

    assert module.same_path(target, target / '..' / 'worktree')


def test_assert_worktree_target_available_allows_empty_directory(tmp_path: Path) -> None:
    target = tmp_path / 'empty'
    target.mkdir()

    module.assert_worktree_target_available((), target)


def test_assert_worktree_target_available_rejects_used_path(tmp_path: Path) -> None:
    target = tmp_path / 'used'
    target.mkdir()
    worktrees = (
        WorktreeInfo(
            path=target,
            head='abc123',
            branch='task/demo',
            is_detached=False,
            is_bare=False,
            is_primary=False,
        ),
    )

    with pytest.raises(RuntimeError, match='already in use'):
        module.assert_worktree_target_available(worktrees, target)


def test_assert_worktree_target_available_rejects_nonempty_directory(tmp_path: Path) -> None:
    target = tmp_path / 'nonempty'
    target.mkdir()
    (target / 'marker.txt').write_text('x', encoding='utf-8')

    with pytest.raises(RuntimeError, match='already exists and is not empty'):
        module.assert_worktree_target_available((), target)
