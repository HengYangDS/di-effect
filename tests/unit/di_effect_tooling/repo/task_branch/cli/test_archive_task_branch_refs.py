"""Tests for task-branch archive CLI wiring."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.task_branch.cli.archive_task_branch_refs as module
from di_effect_tooling.repo.task_branch.archive import ArchivedTaskBranchRef
from di_effect_tooling.repo.task_branch.archive import TaskBranchRefArchiveBatchResult
from tests._namespace import TestNamespace
from tests.unit.di_effect_tooling.repo.task_worktree._support import primary_status
from tests.unit.di_effect_tooling.support.reporting import capture_emit_lines

# ============================================================================
# Private Helpers
# ============================================================================


def _result(
    primary_root: Path, archive_root: Path, *, deleted: bool
) -> TaskBranchRefArchiveBatchResult:
    return TaskBranchRefArchiveBatchResult(
        primary_status=primary_status(primary_root, primary_root),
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


def test_run_emits_archive_summary(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    primary = tmp_path / 'repo'
    archive_root = tmp_path / 'preservation-repo' / 'branch-cleanup-20260401_000000'
    monkeypatch.setattr(
        module,
        'archive_task_branch_refs',
        lambda *args, **kwargs: _result(primary, archive_root, deleted=True),
    )
    messages = capture_emit_lines(monkeypatch, module)

    code = module._run(  # noqa: SLF001
        TestNamespace(
            branch_names=['demo'],
            archive_root=None,
            expected_primary_branch=None,
            delete=True,
        ),
        current_root=primary,
    )

    assert code == 0
    assert messages[0] == f'Archive root: {archive_root.resolve().as_posix()}'
    assert any('Archived task refs: 1' in message for message in messages)
    assert any('Archived task/demo:' in message for message in messages)
    assert any('Deleted local refs: task/demo' in message for message in messages)
    assert any('Primary checkout remains on dev' in message for message in messages)


def test_run_reports_failure(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    primary = tmp_path / 'repo'
    monkeypatch.setattr(
        module,
        'archive_task_branch_refs',
        lambda *args, **kwargs: (_ for _ in ()).throw(RuntimeError('archive failed')),
    )
    messages = capture_emit_lines(monkeypatch, module)

    code = module._run(  # noqa: SLF001
        TestNamespace(
            branch_names=['demo'],
            archive_root=None,
            expected_primary_branch=None,
            delete=False,
        ),
        current_root=primary,
    )

    assert code == 2
    assert messages == ['archive failed']


def test_resolve_cli_path_resolves_relative_archive_root(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.chdir(tmp_path)

    result = module.resolve_cli_path('preservation-root')

    assert result == (tmp_path / 'preservation-root').resolve()
