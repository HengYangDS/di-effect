"""Tests for di_effect_tooling.repo.task_branch.archive."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.task_branch.archive as module
from tests._factories import capture_write_text_path
from tests.unit.di_effect_tooling.repo.task_support import create_task_branch
from tests.unit.di_effect_tooling.repo.task_support import init_repo
from tests.unit.di_effect_tooling.repo.task_support import run_git

# ============================================================================
# Tests
# ============================================================================


def test_archive_task_branch_refs_preserves_bundle_and_deletes_local_ref(tmp_path: Path) -> None:
    repo = init_repo(tmp_path)
    create_task_branch(repo)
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
    deleted_ref = run_git(repo, 'rev-parse', '--verify', 'refs/heads/task/demo', check=False)
    assert deleted_ref.returncode != 0


def test_archive_task_branch_refs_rejects_worktree_bound_branch(tmp_path: Path) -> None:
    repo = init_repo(tmp_path)
    create_task_branch(repo)
    task_worktree = tmp_path / 'di-effect-task-demo'
    run_git(repo, 'worktree', 'add', str(task_worktree), 'task/demo')

    with pytest.raises(RuntimeError, match='active worktree'):
        module.archive_task_branch_refs(
            repo,
            branch_names=('demo',),
            delete=True,
        )


def test_archive_task_branch_refs_uses_unique_default_root_for_same_second_runs(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    repo = init_repo(tmp_path)
    create_task_branch(repo, branch_name='task/demo-one')
    create_task_branch(repo, branch_name='task/demo-two')

    monkeypatch.setattr(module, 'utc_now_token', lambda separator='_', suffix='': '20260401_000000')

    first = module.archive_task_branch_refs(repo, branch_names=('demo-one',), delete=False)
    second = module.archive_task_branch_refs(repo, branch_names=('demo-two',), delete=False)

    assert first.archive_root.name == 'branch-cleanup-20260401_000000'
    assert second.archive_root.name == 'branch-cleanup-20260401_000000-01'
    assert first.archive_root != second.archive_root
    assert first.archived_refs[0].bundle_path.is_file()
    assert second.archived_refs[0].bundle_path.is_file()


def test_write_text_helper_uses_write_text_path(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    target = tmp_path / 'archive' / 'README.txt'
    captured = {}

    monkeypatch.setattr(
        module,
        'write_text_path',
        capture_write_text_path(captured, content_key='payload', coerce_path=True),
    )
    monkeypatch.setattr(module, '_normalize_long_path', lambda path: path)

    module._write_text(target, 'hello\n')  # noqa: SLF001

    assert captured == {
        'path': target,
        'payload': 'hello\n',
        'kwargs': {'encoding': 'utf-8'},
    }
