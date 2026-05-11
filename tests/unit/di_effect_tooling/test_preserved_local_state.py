"""Tests for di_effect_tooling.repo.task_closeout.preserved_state."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.task_closeout.preserved_state as module
from di_effect_compat.runtime.attrs import evolve
from di_effect_tooling.repo.task_closeout.audit import TaskCloseoutAuditEntry
from di_effect_tooling.repo.task_worktree.bootstrap.control import TaskWorktreeBootstrapResult
from di_effect_tooling.repo.task_worktree.handoff.scope import DirtyWorktreeScope
from tests._namespace import TestNamespace
from tests.unit.di_effect_tooling.repo.task_worktree._support import primary_status

# ============================================================================
# Private Helpers
# ============================================================================


def _entry(
    branch_name: str, *, worktree_path: Path, execution_id: str = 'exec-1'
) -> TaskCloseoutAuditEntry:
    return TaskCloseoutAuditEntry(
        branch_name=branch_name,
        branch_head='deadbeef',
        has_active_worktree=True,
        worktree_path=worktree_path.resolve(),
        worktree_dirty=True,
        landed_in_primary=True,
        classification='preserved_local_state',
        branch_to_primary_unique_count=0,
        primary_to_branch_unique_count=0,
        reason_codes=(),
        recommended_command='promote',
        task_id='demo',
        execution_id=execution_id,
        execution_task_branch=branch_name,
        execution_disposition='preserved',
    )


def _bootstrap(
    primary_root: Path, task_branch: str, worktree_path: Path
) -> TaskWorktreeBootstrapResult:
    return TaskWorktreeBootstrapResult(
        task_branch=task_branch,
        worktree_path=worktree_path.resolve(),
        created=True,
        reused_existing=False,
        primary_status=primary_status(primary_root, primary_root),
    )


# ============================================================================
# Tests
# ============================================================================


def test_promote_preserved_task_worktree_reconciles_and_records_active(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    primary = tmp_path / 'repo'
    source = tmp_path / 'repo-task-demo-handoff'
    target = tmp_path / 'repo-task-demo'
    entry = _entry('task/demo-handoff-20260401-140000', worktree_path=source)
    archive_root = tmp_path / 'archive'
    calls = {'order': []}
    retirement_result = TestNamespace(
        branch_name=entry.branch_name,
        worktree_path=source.resolve(),
        archive_result=TestNamespace(
            primary_status=primary_status(primary, primary),
            archive_root=archive_root.resolve(),
            archived_refs=(TestNamespace(branch_name=entry.branch_name, deleted=True),),
        ),
    )
    handoff_result = TestNamespace(
        source_status=primary_status(primary, primary),
        source_branch=entry.branch_name,
        source_worktree_path=source.resolve(),
        task_branch='task/demo',
        worktree_path=target.resolve(),
        bootstrap=_bootstrap(primary, 'task/demo', target),
        scope=DirtyWorktreeScope(
            staged_patch='stage',
            unstaged_patch='work',
            tracked_paths=('packages/demo.py',),
            untracked_paths=('notes.txt',),
        ),
        retirement_result=retirement_result,
    )

    monkeypatch.setattr(
        module,
        'reconcile_task_executions',
        lambda *args, **kwargs: (
            calls['order'].append('reconcile'),
            TestNamespace(blocked_entries=(), reconciled_entries=(), unchanged_entries=()),
        )[1],
    )
    monkeypatch.setattr(
        module,
        'audit_task_closeout',
        lambda *args, **kwargs: (
            calls['order'].append('audit'),
            TestNamespace(primary_status=primary_status(primary, primary), entries=(entry,)),
        )[1],
    )

    def _fake_handoff(*args: object, **kwargs: object) -> object:
        calls['handoff'] = (args, kwargs)
        return handoff_result

    monkeypatch.setattr(module, 'handoff_dirty_task_worktree', _fake_handoff)
    monkeypatch.setattr(
        module,
        'record_task_execution_state',
        lambda *args, **kwargs: calls.setdefault('record', (args, kwargs)),
    )

    result = module.promote_preserved_task_worktree(
        primary,
        source_branch=entry.branch_name,
        current_root=primary,
        delete=True,
    )

    assert calls['order'] == ['reconcile', 'audit']
    assert calls['handoff'][1]['branch_name'] == 'task/demo'
    assert calls['handoff'][1]['base_ref'] == entry.branch_name
    assert calls['handoff'][1]['drop_source'] is True
    assert calls['handoff'][1]['retire_source'] is True
    assert calls['handoff'][1]['delete'] is True
    assert calls['record'][0] == ('demo',)
    assert calls['record'][1]['disposition'] == 'active'
    assert calls['record'][1]['binding'].task_branch == 'task/demo'
    assert calls['record'][1]['binding'].checkout_root == str(target.resolve())
    assert calls['record'][1]['replay'].status == entry.replay_status
    assert calls['record'][1]['explicit_execution_id'] == 'exec-1'
    assert result.task_branch == 'task/demo'
    assert result.retirement_result is retirement_result


def test_promote_preserved_task_worktree_rejects_same_source_target(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    primary = tmp_path / 'repo'
    source = tmp_path / 'repo-task-demo-handoff'
    entry = _entry('task/demo-handoff-20260401-140000', worktree_path=source)
    monkeypatch.setattr(
        module,
        'reconcile_task_executions',
        lambda *args, **kwargs: TestNamespace(
            blocked_entries=(),
            reconciled_entries=(),
            unchanged_entries=(),
        ),
    )
    monkeypatch.setattr(
        module,
        'audit_task_closeout',
        lambda *args, **kwargs: TestNamespace(
            primary_status=primary_status(primary, primary), entries=(entry,)
        ),
    )

    with pytest.raises(RuntimeError, match='must differ from the source branch'):
        module.promote_preserved_task_worktree(
            primary,
            source_branch=entry.branch_name,
            current_root=primary,
            branch_name=entry.branch_name,
        )


def test_promote_preserved_task_worktree_fails_when_reconciliation_is_blocked(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    primary = tmp_path / 'repo'
    source = tmp_path / 'repo-task-demo-handoff'
    blocked = _entry('task/demo-handoff-20260401-140000', worktree_path=source, execution_id='')
    blocked = evolve(
        blocked,
        classification='review',
        reason_codes=('execution_reconciliation_required',),
    )
    monkeypatch.setattr(
        module,
        'reconcile_task_executions',
        lambda *args, **kwargs: TestNamespace(
            blocked_entries=(blocked,),
            reconciled_entries=(),
            unchanged_entries=(),
        ),
    )
    monkeypatch.setattr(
        module,
        'audit_task_closeout',
        lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError('audit should not run')),
    )

    with pytest.raises(RuntimeError, match='Execution authority could not be materialized'):
        module.promote_preserved_task_worktree(
            primary,
            source_branch=blocked.branch_name,
            current_root=primary,
        )
