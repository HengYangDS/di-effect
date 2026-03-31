"""Tests for scripts.git.archive_task_branch_refs."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

from di_effect_tooling.repo.task_branch_archive import ArchivedTaskBranchRef
from di_effect_tooling.repo.task_branch_archive import TaskBranchRefArchiveBatchResult
from di_effect_tooling.repo.worktree_runtime import PrimaryWorktreeStatus
from di_effect_tooling.repo.worktree_runtime import WorktreeInfo
from scripts.git import archive_task_branch_refs as module

# ============================================================================
# Helpers
# ============================================================================


def _status(primary_root: Path) -> PrimaryWorktreeStatus:
    return PrimaryWorktreeStatus(
        current_root=primary_root,
        expected_branch='dev',
        primary_worktree=WorktreeInfo(
            path=primary_root,
            head='abc123',
            branch='dev',
            is_detached=False,
            is_bare=False,
            is_primary=True,
        ),
        current_worktree=WorktreeInfo(
            path=primary_root,
            head='abc123',
            branch='dev',
            is_detached=False,
            is_bare=False,
            is_primary=True,
        ),
        primary_is_current=True,
        primary_is_dirty=False,
        primary_matches_expected=True,
    )


def _result(
    primary_root: Path, archive_root: Path, *, deleted: bool
) -> TaskBranchRefArchiveBatchResult:
    return TaskBranchRefArchiveBatchResult(
        primary_status=_status(primary_root),
        archive_root=archive_root.resolve(),
        archived_refs=(
            ArchivedTaskBranchRef(
                branch_name='task/demo',
                branch_head='deadbeef',
                archive_dir=(archive_root / 'task-demo').resolve(),
                bundle_path=(archive_root / 'task-demo' / 'task-demo.bundle').resolve(),
                remote_refs_at_head=(),
                branch_to_primary_unique_count=1,
                primary_to_branch_unique_count=0,
                deleted=deleted,
            ),
        ),
    )


# ============================================================================
# Tests
# ============================================================================


def test_run_emits_archive_summary(monkeypatch, tmp_path: Path) -> None:
    primary = tmp_path / 'repo'
    archive_root = tmp_path / 'preservation-repo' / 'branch-cleanup-20260401_000000'
    messages = []
    monkeypatch.setattr(
        module,
        'archive_task_branch_refs',
        lambda *args, **kwargs: _result(primary, archive_root, deleted=True),
    )
    monkeypatch.setattr(module, 'emit_line', lambda message, **_kwargs: messages.append(message))

    code = module._run(  # noqa: SLF001
        SimpleNamespace(
            branch_names=['demo'],
            archive_root=None,
            expected_primary_branch=None,
            delete=True,
        ),
        current_root=primary,
    )

    assert code == 0
    assert messages[0] == 'Archive root: {0}'.format(archive_root.resolve().as_posix())
    assert any('Archived task refs: 1' in message for message in messages)
    assert any('Archived task/demo:' in message for message in messages)
    assert any('Deleted local refs: task/demo' in message for message in messages)
    assert any('Primary checkout remains on dev' in message for message in messages)


def test_run_reports_failure(monkeypatch, tmp_path: Path) -> None:
    primary = tmp_path / 'repo'
    messages = []
    monkeypatch.setattr(
        module,
        'archive_task_branch_refs',
        lambda *args, **kwargs: (_ for _ in ()).throw(RuntimeError('archive failed')),
    )
    monkeypatch.setattr(module, 'emit_line', lambda message, **_kwargs: messages.append(message))

    code = module._run(  # noqa: SLF001
        SimpleNamespace(
            branch_names=['demo'],
            archive_root=None,
            expected_primary_branch=None,
            delete=False,
        ),
        current_root=primary,
    )

    assert code == 2
    assert messages == ['archive failed']


def test_resolve_target_path_resolves_relative_archive_root(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.chdir(tmp_path)

    result = module._resolve_target_path('preservation-root')  # noqa: SLF001

    assert result == (tmp_path / 'preservation-root').resolve()
