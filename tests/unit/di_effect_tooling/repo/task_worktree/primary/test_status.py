"""Tests for di_effect_tooling.repo.task_worktree.primary.status."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from unittest.mock import patch

import pytest

import di_effect_tooling.repo.task_worktree.primary.status as module
from tests._task_worktree_fixtures import completed
from tests._task_worktree_fixtures import make_linked_checkout
from tests._task_worktree_fixtures import make_primary_checkout

# ============================================================================
# Tests
# ============================================================================


def test_list_git_worktrees_parses_primary_and_linked_rows(tmp_path: Path) -> None:
    primary = make_primary_checkout(tmp_path / 'di-effect')
    task = make_linked_checkout(tmp_path / 'di-effect-task-demo')
    payload = '\n'.join(
        [
            f'worktree {primary.as_posix()}',
            'HEAD abc123',
            'branch refs/heads/dev',
            '',
            f'worktree {task.as_posix()}',
            'HEAD def456',
            'branch refs/heads/task/demo',
            '',
        ]
    )

    with patch.object(module, 'run_command', return_value=completed(stdout=payload)):
        result = module.list_git_worktrees(primary)

    assert result[0].path == primary.resolve()
    assert result[0].branch == 'dev'
    assert result[0].is_primary is True
    assert result[1].path == task.resolve()
    assert result[1].branch == 'task/demo'
    assert result[1].is_primary is False


def test_list_git_worktrees_marks_prunable_rows(tmp_path: Path) -> None:
    primary = make_primary_checkout(tmp_path / 'di-effect')
    task = tmp_path / 'di-effect-task-demo'
    payload = '\n'.join(
        [
            f'worktree {primary.as_posix()}',
            'HEAD abc123',
            'branch refs/heads/dev',
            '',
            f'worktree {task.as_posix()}',
            'HEAD def456',
            'branch refs/heads/task/demo',
            'prunable gitdir file points to non-existent location',
            '',
        ]
    )

    with patch.object(module, 'run_command', return_value=completed(stdout=payload)):
        result = module.list_git_worktrees(primary)

    assert result[1].path == task.resolve()
    assert result[1].branch == 'task/demo'
    assert result[1].is_prunable is True
    assert result[1].prunable_reason == 'gitdir file points to non-existent location'


def test_list_git_worktrees_marks_locked_rows(tmp_path: Path) -> None:
    primary = make_primary_checkout(tmp_path / 'di-effect')
    task = make_linked_checkout(tmp_path / 'di-effect-task-demo')
    payload = '\n'.join(
        [
            f'worktree {primary.as_posix()}',
            'HEAD abc123',
            'branch refs/heads/dev',
            '',
            f'worktree {task.as_posix()}',
            'HEAD def456',
            'branch refs/heads/task/demo',
            'locked retained for external validation',
            '',
        ]
    )

    with patch.object(module, 'run_command', return_value=completed(stdout=payload)):
        result = module.list_git_worktrees(primary)

    assert result[1].path == task.resolve()
    assert result[1].branch == 'task/demo'
    assert result[1].is_locked is True
    assert result[1].lock_reason == 'retained for external validation'


def test_list_git_worktrees_reads_lock_from_linked_gitdir_when_porcelain_omits_it(
    tmp_path: Path,
) -> None:
    primary = make_primary_checkout(tmp_path / 'di-effect')
    task = make_linked_checkout(tmp_path / 'di-effect-task-demo')
    linked_gitdir = tmp_path / '.git' / 'worktrees' / 'demo'
    linked_gitdir.mkdir(parents=True, exist_ok=True)
    (linked_gitdir / 'locked').write_text('retained for external validation\n', encoding='utf-8')
    payload = '\n'.join(
        [
            f'worktree {primary.as_posix()}',
            'HEAD abc123',
            'branch refs/heads/dev',
            '',
            f'worktree {task.as_posix()}',
            'HEAD def456',
            'branch refs/heads/task/demo',
            '',
        ]
    )

    with patch.object(module, 'run_command', return_value=completed(stdout=payload)):
        result = module.list_git_worktrees(primary)

    assert result[1].is_locked is True
    assert result[1].lock_reason == 'retained for external validation'


def test_list_git_worktrees_marks_missing_paths_prunable(tmp_path: Path) -> None:
    primary = make_primary_checkout(tmp_path / 'di-effect')
    task = tmp_path / 'di-effect-task-demo'
    payload = '\n'.join(
        [
            f'worktree {primary.as_posix()}',
            'HEAD abc123',
            'branch refs/heads/dev',
            '',
            f'worktree {task.as_posix()}',
            'HEAD def456',
            'branch refs/heads/task/demo',
            '',
        ]
    )

    with patch.object(module, 'run_command', return_value=completed(stdout=payload)):
        result = module.list_git_worktrees(primary)

    assert result[1].path == task.resolve()
    assert result[1].branch == 'task/demo'
    assert result[1].is_prunable is True
    assert result[1].prunable_reason == 'worktree path missing'


def test_list_git_worktrees_raises_when_git_command_fails(tmp_path: Path) -> None:
    primary = make_primary_checkout(tmp_path / 'di-effect')

    with (
        patch.object(
            module,
            'run_command',
            return_value=completed(returncode=128, stderr='fatal: worktree metadata unavailable'),
        ),
        pytest.raises(
            RuntimeError,
            match='Failed to run git worktree list --porcelain: fatal: worktree metadata unavailable',
        ),
    ):
        module.list_git_worktrees(primary)


def test_evaluate_primary_worktree_branch_uses_first_primary_entry(tmp_path: Path) -> None:
    primary = make_primary_checkout(tmp_path / 'di-effect')
    task = make_linked_checkout(tmp_path / 'di-effect-task-demo')
    worktrees = (
        module.WorktreeInfo(
            path=primary,
            head='abc123',
            branch='dev',
            is_detached=False,
            is_bare=False,
            is_primary=True,
        ),
        module.WorktreeInfo(
            path=task,
            head='def456',
            branch='task/demo',
            is_detached=False,
            is_bare=False,
            is_primary=False,
        ),
    )

    with (
        patch.object(module, 'list_git_worktrees', return_value=worktrees),
        patch.object(
            module,
            'git_is_dirty',
            return_value=False,
        ),
    ):
        status = module.evaluate_primary_worktree_branch(
            task,
            current_root=task,
            expected_branch='dev',
        )

    assert status.primary_worktree.path == primary
    assert status.current_worktree.path == task
    assert status.primary_is_current is False
    assert status.primary_matches_expected is True
