"""Tests for di_effect_tooling.repo.task_worktree_retirement."""

# ============================================================================
# Imports
# ============================================================================

import subprocess
from pathlib import Path

import pytest

import di_effect_tooling.repo.task_worktree_retirement as module

# ============================================================================
# Helpers
# ============================================================================


def _run_git(root: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(
        ['git', *args],
        cwd=root,
        check=check,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        universal_newlines=True,
    )


def _init_repo(tmp_path: Path) -> Path:
    repo = tmp_path / 'di-effect'
    repo.mkdir(parents=True, exist_ok=True)
    _run_git(repo, 'init')
    _run_git(repo, 'config', 'user.email', 'test@example.com')
    _run_git(repo, 'config', 'user.name', 'Test User')
    (repo / 'README.md').write_text('base\n', encoding='utf-8')
    _run_git(repo, 'add', 'README.md')
    _run_git(repo, 'commit', '-m', 'init')
    _run_git(repo, 'branch', '-M', 'dev')
    return repo


def _create_task_branch(repo: Path, *, branch_name: str = 'task/demo') -> None:
    _run_git(repo, 'checkout', '-b', branch_name)
    (repo / 'README.md').write_text('task branch\n', encoding='utf-8')
    _run_git(repo, 'commit', '-am', 'task branch commit')
    _run_git(repo, 'checkout', 'dev')


def _add_task_worktree(repo: Path, tmp_path: Path, *, branch_name: str = 'task/demo') -> Path:
    task_worktree = tmp_path / 'di-effect-task-demo'
    _run_git(repo, 'worktree', 'add', str(task_worktree), branch_name)
    return task_worktree


# ============================================================================
# Tests
# ============================================================================


def test_retire_task_worktree_removes_clean_worktree_and_deletes_ref(tmp_path: Path) -> None:
    repo = _init_repo(tmp_path)
    _create_task_branch(repo)
    task_worktree = _add_task_worktree(repo, tmp_path)
    _run_git(repo, 'merge', '--ff-only', 'task/demo')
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
    deleted_ref = _run_git(repo, 'rev-parse', '--verify', 'refs/heads/task/demo', check=False)
    assert deleted_ref.returncode != 0
    listed = _run_git(repo, 'worktree', 'list', '--porcelain')
    assert str(task_worktree) not in listed.stdout


def test_retire_task_worktree_rejects_dirty_task_worktree(tmp_path: Path) -> None:
    repo = _init_repo(tmp_path)
    _create_task_branch(repo)
    task_worktree = _add_task_worktree(repo, tmp_path)
    _run_git(repo, 'merge', '--ff-only', 'task/demo')
    (task_worktree / 'README.md').write_text('dirty\n', encoding='utf-8')

    with pytest.raises(RuntimeError, match='Task worktree is dirty'):
        module.retire_task_worktree(repo, branch_name='demo')


def test_retire_task_worktree_rejects_unmerged_branch(tmp_path: Path) -> None:
    repo = _init_repo(tmp_path)
    _create_task_branch(repo)
    _add_task_worktree(repo, tmp_path)

    with pytest.raises(RuntimeError, match='not yet landed in dev'):
        module.retire_task_worktree(repo, branch_name='demo')


def test_retire_task_worktree_rejects_current_checkout_equal_task_worktree(tmp_path: Path) -> None:
    repo = _init_repo(tmp_path)
    _create_task_branch(repo)
    task_worktree = _add_task_worktree(repo, tmp_path)
    _run_git(repo, 'merge', '--ff-only', 'task/demo')

    with pytest.raises(RuntimeError, match='current checkout'):
        module.retire_task_worktree(
            repo,
            branch_name='demo',
            current_root=task_worktree,
        )

    assert task_worktree.exists()


def test_retire_task_worktree_accepts_patch_equivalent_landing(tmp_path: Path) -> None:
    repo = _init_repo(tmp_path)
    _create_task_branch(repo)
    task_worktree = _add_task_worktree(repo, tmp_path)
    task_head = _run_git(repo, 'rev-parse', 'task/demo').stdout.strip()
    _run_git(repo, 'cherry-pick', task_head)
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
    deleted_ref = _run_git(repo, 'rev-parse', '--verify', 'refs/heads/task/demo', check=False)
    assert deleted_ref.returncode != 0
