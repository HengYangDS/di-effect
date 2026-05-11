"""Tests for task-execution reconciliation CLI wiring."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.task_execution.cli.reconcile_task_executions as module
from di_effect_tooling.repo.task_closeout.audit import TaskCloseoutAuditEntry
from di_effect_tooling.repo.task_execution.reconcile import TaskExecutionReconciliationEntry
from di_effect_tooling.repo.task_execution.reconcile import TaskExecutionReconciliationResult
from tests._namespace import TestNamespace
from tests.unit.di_effect_tooling.repo.task_worktree._support import primary_status
from tests.unit.di_effect_tooling.support.reporting import capture_emit_lines

# ============================================================================
# Private Helpers
# ============================================================================


def _unchanged_entry(branch_name: str, *, worktree_path: Path) -> TaskCloseoutAuditEntry:
    return TaskCloseoutAuditEntry(
        branch_name=branch_name,
        branch_head='deadbeef',
        has_active_worktree=True,
        worktree_path=worktree_path.resolve(),
        worktree_dirty=False,
        landed_in_primary=False,
        classification='active_local_state',
        branch_to_primary_unique_count=0,
        primary_to_branch_unique_count=0,
        reason_codes=(),
        recommended_command='reconcile',
        task_id='keep',
        execution_id='exec-keep',
        execution_task_branch=branch_name,
        execution_disposition='active',
    )


def _blocked_entry(branch_name: str, *, worktree_path: Path) -> TaskCloseoutAuditEntry:
    return TaskCloseoutAuditEntry(
        branch_name=branch_name,
        branch_head='deadbeef',
        has_active_worktree=True,
        worktree_path=worktree_path.resolve(),
        worktree_dirty=True,
        landed_in_primary=False,
        classification='review',
        branch_to_primary_unique_count=0,
        primary_to_branch_unique_count=0,
        reason_codes=('execution_reconciliation_required',),
        recommended_command='reconcile',
        task_id='demo',
        execution_id='',
        execution_task_branch='',
        execution_disposition='',
    )


# ============================================================================
# Tests
# ============================================================================


def test_run_emits_materialized_and_unchanged_summary(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    primary = tmp_path / 'repo'
    result = TaskExecutionReconciliationResult(
        primary_status=primary_status(primary, primary),
        reconciled_entries=(
            TaskExecutionReconciliationEntry(
                branch_name='task/demo',
                task_id='demo',
                disposition='active',
                execution_id='exec-1',
                worktree_path=(tmp_path / 'repo-task-demo').resolve(),
                classification='active_local_state',
            ),
        ),
        unchanged_entries=(
            _unchanged_entry('task/keep', worktree_path=tmp_path / 'repo-task-keep'),
        ),
        blocked_entries=(),
    )
    monkeypatch.setattr(module, 'reconcile_task_executions', lambda *args, **kwargs: result)
    messages = capture_emit_lines(monkeypatch, module)

    code = module._run(  # noqa: SLF001
        TestNamespace(branch_names=['demo', 'keep'], expected_primary_branch=None),
        current_root=primary,
    )

    assert code == 0
    assert messages[0] == 'Materialized task executions: 1'
    assert any(
        'Materialized task/demo: task_id=demo; execution_id=exec-1; disposition=active' in message
        for message in messages
    )
    assert any('Unchanged task branches: 1' in message for message in messages)
    assert any(
        'Unchanged task/keep: execution_id=exec-keep; disposition=active' in message
        for message in messages
    )
    assert any('Primary checkout remains on dev' in message for message in messages)


def test_run_reports_blocked_entries(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    primary = tmp_path / 'repo'
    result = TaskExecutionReconciliationResult(
        primary_status=primary_status(primary, primary),
        reconciled_entries=(),
        unchanged_entries=(),
        blocked_entries=(_blocked_entry('task/demo', worktree_path=tmp_path / 'repo-task-demo'),),
    )
    monkeypatch.setattr(module, 'reconcile_task_executions', lambda *args, **kwargs: result)
    messages = capture_emit_lines(monkeypatch, module)

    code = module._run(  # noqa: SLF001
        TestNamespace(branch_names=['demo'], expected_primary_branch=None),
        current_root=primary,
    )

    assert code == 2
    assert any('Blocked task branches: 1' in message for message in messages)
    assert any(
        'Blocked task/demo: classification=review; reason_codes=execution_reconciliation_required'
        in message
        for message in messages
    )
    assert any('Primary checkout remains on dev' in message for message in messages)


def test_run_prepares_cli_args_before_dispatch(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    calls = {}
    ctx = object()

    def _fake_prepare_cli_args(ctx_value: object, **kwargs: object) -> object:
        calls['ctx'] = ctx_value
        calls['cli_kwargs'] = kwargs
        return TestNamespace(
            branch_names=kwargs['branch_names'],
            expected_primary_branch=kwargs['expected_primary_branch'],
        )

    monkeypatch.setattr(module, 'prepare_cli_args', _fake_prepare_cli_args, raising=False)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    def _fake_run(args: object, *, current_root: object) -> int:
        calls['run'] = (args, current_root)
        return 11

    monkeypatch.setattr(module, '_run', _fake_run)

    code = module.run(
        ctx=ctx,
        branch_names=['demo', 'task/other'],
        expected_primary_branch='dev',
        config_path='config.toml',
        config_section='tools.reconcile',
        log_json=True,
    )

    assert code == 11
    assert calls['ctx'] is ctx
    assert calls['run'][0].branch_names == ['demo', 'task/other']
    assert calls['run'][0].expected_primary_branch == 'dev'
    assert calls['cli_kwargs']['config_path'] == 'config.toml'
    assert calls['cli_kwargs']['config_section'] == 'tools.reconcile'
    assert calls['cli_kwargs']['log_json'] is True
    assert calls['cli_kwargs']['script_path'] == Path(module.__file__).resolve()
    assert calls['run'][1] == tmp_path
