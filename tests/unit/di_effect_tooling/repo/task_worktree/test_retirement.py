"""Tests for di_effect_tooling.repo.task_worktree.retirement."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.task_worktree.retirement as module
from tests._task_git_lifecycle import add_task_worktree
from tests._task_git_lifecycle import create_task_branch
from tests._task_git_lifecycle import init_repo
from tests._task_git_lifecycle import run_git

# ============================================================================
# Tests
# ============================================================================


def test_retire_task_worktree_removes_clean_worktree_and_deletes_ref(tmp_path: Path) -> None:
    repo = init_repo(tmp_path)
    create_task_branch(repo)
    task_worktree = add_task_worktree(repo, tmp_path)
    run_git(repo, 'merge', '--ff-only', 'task/demo')
    archive_root = tmp_path / 'archive'

    result = module.retire_task_worktree(
        repo,
        branch_name='demo',
        archive_root=archive_root,
        delete=True,
    )

    assert result.branch_name == 'task/demo'
    assert result.worktree_path == task_worktree.resolve()
    assert not task_worktree.exists()
    assert result.archive_result.archive_root == archive_root.resolve()
    assert result.archive_result.archived_refs[0].deleted is True
    assert result.archive_result.archived_refs[0].bundle_path.is_file()
    deleted_ref = run_git(repo, 'rev-parse', '--verify', 'refs/heads/task/demo', check=False)
    assert deleted_ref.returncode != 0
    listed = run_git(repo, 'worktree', 'list', '--porcelain')
    assert str(task_worktree) not in listed.stdout


def test_retire_task_worktree_rejects_dirty_task_worktree(tmp_path: Path) -> None:
    repo = init_repo(tmp_path)
    create_task_branch(repo)
    task_worktree = add_task_worktree(repo, tmp_path)
    run_git(repo, 'merge', '--ff-only', 'task/demo')
    (task_worktree / 'README.md').write_text('dirty\n', encoding='utf-8')

    with pytest.raises(RuntimeError, match='Task worktree is dirty'):
        module.retire_task_worktree(repo, branch_name='demo')


def test_retire_task_worktree_rejects_locked_task_worktree(tmp_path: Path) -> None:
    repo = init_repo(tmp_path)
    create_task_branch(repo)
    task_worktree = add_task_worktree(repo, tmp_path)
    run_git(repo, 'merge', '--ff-only', 'task/demo')
    run_git(
        repo,
        'worktree',
        'lock',
        '--reason',
        'retained for external validation',
        str(task_worktree),
    )

    with pytest.raises(RuntimeError, match='Task worktree is locked'):
        module.retire_task_worktree(repo, branch_name='demo')

    assert task_worktree.exists()


def test_retire_task_worktree_rejects_unmerged_branch(tmp_path: Path) -> None:
    repo = init_repo(tmp_path)
    create_task_branch(repo)
    add_task_worktree(repo, tmp_path)

    with pytest.raises(RuntimeError, match='not yet landed in dev'):
        module.retire_task_worktree(repo, branch_name='demo')


def test_retire_task_worktree_can_preserve_unlanded_clean_worktree(
    tmp_path: Path,
) -> None:
    repo = init_repo(tmp_path)
    create_task_branch(repo)
    task_worktree = add_task_worktree(repo, tmp_path)
    archive_root = tmp_path / 'archive'

    result = module.retire_task_worktree(
        repo,
        branch_name='demo',
        archive_root=archive_root,
        preserve_unlanded=True,
        delete=True,
    )

    archived_ref = result.archive_result.archived_refs[0]
    assert result.branch_name == 'task/demo'
    assert result.worktree_path == task_worktree.resolve()
    assert not task_worktree.exists()
    assert archived_ref.branch_to_primary_unique_count == 1
    assert archived_ref.deleted is True
    deleted_ref = run_git(repo, 'rev-parse', '--verify', 'refs/heads/task/demo', check=False)
    assert deleted_ref.returncode != 0


def test_retire_task_worktree_rejects_current_checkout_equal_task_worktree(tmp_path: Path) -> None:
    repo = init_repo(tmp_path)
    create_task_branch(repo)
    task_worktree = add_task_worktree(repo, tmp_path)
    run_git(repo, 'merge', '--ff-only', 'task/demo')

    with pytest.raises(RuntimeError, match='current checkout'):
        module.retire_task_worktree(
            repo,
            branch_name='demo',
            current_root=task_worktree,
        )

    assert task_worktree.exists()


def test_retire_task_worktree_accepts_patch_equivalent_landing(tmp_path: Path) -> None:
    repo = init_repo(tmp_path)
    create_task_branch(repo)
    task_worktree = add_task_worktree(repo, tmp_path)
    task_head = run_git(repo, 'rev-parse', 'task/demo').stdout.strip()
    run_git(repo, 'cherry-pick', task_head)
    archive_root = tmp_path / 'archive'

    result = module.retire_task_worktree(
        repo,
        branch_name='demo',
        archive_root=archive_root,
        delete=True,
    )

    assert result.branch_name == 'task/demo'
    assert result.worktree_path == task_worktree.resolve()
    assert not task_worktree.exists()
    deleted_ref = run_git(repo, 'rev-parse', '--verify', 'refs/heads/task/demo', check=False)
    assert deleted_ref.returncode != 0
