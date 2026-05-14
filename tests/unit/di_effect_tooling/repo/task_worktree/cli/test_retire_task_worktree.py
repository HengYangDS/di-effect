"""Tests for task-worktree retirement CLI wiring."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.task_worktree.cli.worktree.retire as module
from di_effect_tooling.repo.task_branch.archive import ArchivedTaskBranchRef
from di_effect_tooling.repo.task_branch.archive import TaskBranchRefArchiveBatchResult
from di_effect_tooling.repo.task_worktree.retirement import TaskWorktreeRetirementResult
from tests._namespace import TestNamespace
from tests._task_worktree_support import primary_status
from tests._tooling_reporting_support import capture_emit_lines

# ============================================================================
# Private Helpers
# ============================================================================


def _result(
    primary_root: Path,
    task_root: Path,
    archive_root: Path,
    *,
    deleted: bool,
) -> TaskWorktreeRetirementResult:
    return TaskWorktreeRetirementResult(
        branch_name='task/demo',
        worktree_path=task_root.resolve(),
        archive_result=TaskBranchRefArchiveBatchResult(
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
        ),
    )


# ============================================================================
# Tests
# ============================================================================


def test_run_emits_retirement_summary(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    primary = tmp_path / 'repo'
    task_root = tmp_path / 'repo-task-demo'
    archive_root = tmp_path / 'archive'
    calls = {}

    def _fake_retire(*args: object, **kwargs: object) -> TaskWorktreeRetirementResult:
        calls['retire'] = (args, kwargs)
        return _result(primary, task_root, archive_root, deleted=True)

    monkeypatch.setattr(
        module,
        'retire_task_worktree',
        _fake_retire,
    )
    messages = capture_emit_lines(monkeypatch, module)

    code = module._run(  # noqa: SLF001
        TestNamespace(
            branch='demo',
            archive_root=None,
            expected_primary_branch=None,
            preserve_unlanded=True,
            delete=True,
        ),
        current_root=primary,
    )

    assert code == 0
    assert messages[0] == 'Retired task branch: task/demo'
    assert calls['retire'][1]['preserve_unlanded'] is True
    assert any('Removed worktree:' in message for message in messages)
    assert any('Archive root:' in message for message in messages)
    assert any('Archived task refs: 1' in message for message in messages)
    assert any('Deleted local refs: task/demo' in message for message in messages)
    assert any('Primary checkout remains on dev' in message for message in messages)


def test_run_reports_preserved_ref_when_delete_disabled(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    primary = tmp_path / 'repo'
    task_root = tmp_path / 'repo-task-demo'
    archive_root = tmp_path / 'archive'
    monkeypatch.setattr(
        module,
        'retire_task_worktree',
        lambda *args, **kwargs: _result(primary, task_root, archive_root, deleted=False),
    )
    messages = capture_emit_lines(monkeypatch, module)

    code = module._run(  # noqa: SLF001
        TestNamespace(
            branch='demo',
            archive_root=None,
            expected_primary_branch=None,
            preserve_unlanded=False,
            delete=False,
        ),
        current_root=primary,
    )

    assert code == 0
    assert any(
        'Local refs preserved; re-run with --delete to remove them.' in message
        for message in messages
    )


def test_run_reports_failure(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    primary = tmp_path / 'repo'
    monkeypatch.setattr(
        module,
        'retire_task_worktree',
        lambda *args, **kwargs: (_ for _ in ()).throw(RuntimeError('retirement failed')),
    )
    messages = capture_emit_lines(monkeypatch, module)

    code = module._run(  # noqa: SLF001
        TestNamespace(
            branch='demo',
            archive_root=None,
            expected_primary_branch=None,
            preserve_unlanded=False,
            delete=False,
        ),
        current_root=primary,
    )

    assert code == 2
    assert messages == ['retirement failed']


def test_run_prepares_cli_args_before_dispatch(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    calls = {}
    ctx = object()

    def _fake_prepare_cli_args(ctx_value: object, **kwargs: object) -> object:
        calls['ctx'] = ctx_value
        calls['cli_kwargs'] = kwargs
        return TestNamespace(
            branch=kwargs['branch'],
            archive_root=kwargs['archive_root'],
            expected_primary_branch=kwargs['expected_primary_branch'],
            preserve_unlanded=kwargs['preserve_unlanded'],
            delete=kwargs['delete'],
        )

    monkeypatch.setattr(module, 'prepare_cli_args', _fake_prepare_cli_args, raising=False)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    def _fake_run(args: object, *, current_root: object) -> int:
        calls['run'] = (args, current_root)
        return 17

    monkeypatch.setattr(module, '_run', _fake_run)

    code = module.run(
        ctx=ctx,
        branch='demo',
        archive_root='archive',
        expected_primary_branch='dev',
        preserve_unlanded=True,
        delete=True,
        config_path='config.toml',
        config_section='tools.retire',
        log_json=True,
    )

    assert code == 17
    assert calls['ctx'] is ctx
    assert calls['run'][0].branch == 'demo'
    assert calls['run'][0].preserve_unlanded is True
    assert calls['run'][0].archive_root == 'archive'
    assert calls['run'][0].expected_primary_branch == 'dev'
    assert calls['run'][0].delete is True
    assert calls['cli_kwargs']['config_path'] == 'config.toml'
    assert calls['cli_kwargs']['config_section'] == 'tools.retire'
    assert calls['cli_kwargs']['log_json'] is True
    assert calls['cli_kwargs']['script_path'] == Path(module.__file__).resolve()
    assert calls['run'][1] == tmp_path
