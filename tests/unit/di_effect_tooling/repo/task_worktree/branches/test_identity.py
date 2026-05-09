"""Tests for di_effect_tooling.repo.task_worktree.branches.identity."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.task_worktree.branches.identity as module
from tests.unit.di_effect_tooling.repo.task_worktree._support import make_primary_checkout

# ============================================================================
# Tests
# ============================================================================


def test_normalize_task_branch_name_accepts_task_prefix() -> None:
    assert module.normalize_task_branch_name('task/demo-branch') == 'task/demo-branch'


def test_normalize_task_branch_name_adds_task_prefix() -> None:
    assert module.normalize_task_branch_name('demo-branch') == 'task/demo-branch'


def test_normalize_task_branch_name_rejects_non_task_slash_prefix() -> None:
    with pytest.raises(ValueError, match='task/\\*'):
        module.normalize_task_branch_name('feature/demo')


def test_build_default_task_worktree_path_uses_primary_root_name(tmp_path: Path) -> None:
    primary = make_primary_checkout(tmp_path / 'di-effect')

    result = module.build_default_task_worktree_path(primary, 'task/demo-branch')

    assert result == tmp_path / 'di-effect-task-demo-branch'
