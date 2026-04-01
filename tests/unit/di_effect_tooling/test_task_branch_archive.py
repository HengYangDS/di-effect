"""Tests for di_effect_tooling.repo.task_branch_archive."""

# ============================================================================
# Imports
# ============================================================================

import subprocess
from datetime import datetime
from datetime import timezone
from pathlib import Path

import pytest

import di_effect_tooling.repo.task_branch_archive as module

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


# ============================================================================
# Tests
# ============================================================================


def test_archive_task_branch_refs_preserves_bundle_and_deletes_local_ref(tmp_path: Path) -> None:
    repo = _init_repo(tmp_path)
    _create_task_branch(repo)
    archive_root = tmp_path / 'archive'

    result = module.archive_task_branch_refs(
        repo,
        branch_names=('demo',),
        archive_root=archive_root,
        delete=True,
    )

    assert result.primary_status.expected_branch == 'dev'
    assert result.archive_root == archive_root.resolve()
    assert (result.archive_root / 'README.txt').is_file()
    assert len(result.archived_refs) == 1
    archived = result.archived_refs[0]
    assert archived.branch_name == 'task/demo'
    assert archived.deleted is True
    assert archived.bundle_path.is_file()
    assert (archived.archive_dir / 'bundle-verify.txt').is_file()
    assert archived.branch_to_primary_unique_count == 1
    assert archived.primary_to_branch_unique_count == 0
    deleted_ref = _run_git(repo, 'rev-parse', '--verify', 'refs/heads/task/demo', check=False)
    assert deleted_ref.returncode != 0


def test_archive_task_branch_refs_rejects_worktree_bound_branch(tmp_path: Path) -> None:
    repo = _init_repo(tmp_path)
    _create_task_branch(repo)
    task_worktree = tmp_path / 'di-effect-task-demo'
    _run_git(repo, 'worktree', 'add', str(task_worktree), 'task/demo')

    with pytest.raises(RuntimeError, match='active worktree'):
        module.archive_task_branch_refs(
            repo,
            branch_names=('demo',),
            delete=True,
        )


def test_archive_task_branch_refs_uses_unique_default_root_for_same_second_runs(
    monkeypatch,
    tmp_path: Path,
) -> None:
    repo = _init_repo(tmp_path)
    _create_task_branch(repo, branch_name='task/demo-one')
    _create_task_branch(repo, branch_name='task/demo-two')
    fixed_now = datetime(2026, 4, 1, 0, 0, 0, tzinfo=timezone.utc)

    class _FrozenDateTime:
        @staticmethod
        def now(_tz=None):
            return fixed_now

    monkeypatch.setattr(module, 'datetime', _FrozenDateTime)

    first = module.archive_task_branch_refs(repo, branch_names=('demo-one',), delete=False)
    second = module.archive_task_branch_refs(repo, branch_names=('demo-two',), delete=False)

    assert first.archive_root.name == 'branch-cleanup-20260401_000000'
    assert second.archive_root.name == 'branch-cleanup-20260401_000000-01'
    assert first.archive_root != second.archive_root
    assert first.archived_refs[0].bundle_path.is_file()
    assert second.archived_refs[0].bundle_path.is_file()
