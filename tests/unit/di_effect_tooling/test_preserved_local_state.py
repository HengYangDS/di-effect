"""Tests for di_effect_tooling.repo.preserved_local_state."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

import pytest

import di_effect_tooling.repo.preserved_local_state as module
from di_effect_tooling.repo.dirty_worktree_handoff import DirtyWorktreeScope
from di_effect_tooling.repo.task_closeout import TaskCloseoutAuditEntry
from di_effect_tooling.repo.task_worktree import TaskWorktreeBootstrapResult
from di_effect_tooling.repo.worktree_runtime import PrimaryWorktreeStatus
from di_effect_tooling.repo.worktree_runtime import WorktreeInfo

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
        primary_status=_status(primary_root),
    )


def _patch_execution_registry(monkeypatch) -> None:
    monkeypatch.setattr(
        module,
        'execution_registry_path',
        lambda root: Path(root).resolve() / 'var' / 'tools' / 'agents' / 'executions.json',
    )
    monkeypatch.setattr(
        module,
        'execution_registry_lock_path',
        lambda root: Path(root).resolve() / 'var' / 'tools' / 'agents' / '.lock',
    )


# ============================================================================
# Tests
# ============================================================================


def test_promote_preserved_task_worktree_reconciles_and_records_active(
    monkeypatch,
    tmp_path: Path,
) -> None:
    primary = tmp_path / 'repo'
    _patch_execution_registry(monkeypatch)
    source = tmp_path / 'repo-task-demo-handoff'
    target = tmp_path / 'repo-task-demo'
    entry = _entry('task/demo-handoff-20260401-140000', worktree_path=source)
    archive_root = tmp_path / 'archive'
    calls = {'order': []}
    retirement_result = SimpleNamespace(
        branch_name=entry.branch_name,
        worktree_path=source.resolve(),
        archive_result=SimpleNamespace(
            primary_status=_status(primary),
            archive_root=archive_root.resolve(),
            archived_refs=(SimpleNamespace(branch_name=entry.branch_name, deleted=True),),
        ),
    )
    handoff_result = SimpleNamespace(
        source_status=_status(primary),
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
            SimpleNamespace(blocked_entries=(), reconciled_entries=(), unchanged_entries=()),
        )[1],
    )
    monkeypatch.setattr(
        module,
        'audit_task_closeout',
        lambda *args, **kwargs: (
            calls['order'].append('audit'),
            SimpleNamespace(primary_status=_status(primary), entries=(entry,)),
        )[1],
    )

    def _fake_handoff(*args, **kwargs):
        calls['handoff'] = (args, kwargs)
        return handoff_result

    monkeypatch.setattr(module, 'handoff_dirty_task_worktree', _fake_handoff)
    monkeypatch.setattr(
        module,
        'record_task_closeout',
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
    assert calls['record'][1]['task_branch'] == 'task/demo'
    assert calls['record'][1]['checkout_root'] == str(target.resolve())
    assert calls['record'][1]['explicit_execution_id'] == 'exec-1'
    assert result.task_branch == 'task/demo'
    assert result.retirement_result is retirement_result


def test_promote_preserved_task_worktree_rejects_same_source_target(
    monkeypatch,
    tmp_path: Path,
) -> None:
    primary = tmp_path / 'repo'
    source = tmp_path / 'repo-task-demo-handoff'
    entry = _entry('task/demo-handoff-20260401-140000', worktree_path=source)
    monkeypatch.setattr(
        module,
        'reconcile_task_executions',
        lambda *args, **kwargs: SimpleNamespace(
            blocked_entries=(),
            reconciled_entries=(),
            unchanged_entries=(),
        ),
    )
    monkeypatch.setattr(
        module,
        'audit_task_closeout',
        lambda *args, **kwargs: SimpleNamespace(primary_status=_status(primary), entries=(entry,)),
    )

    with pytest.raises(RuntimeError, match='must differ from the source branch'):
        module.promote_preserved_task_worktree(
            primary,
            source_branch=entry.branch_name,
            current_root=primary,
            branch_name=entry.branch_name,
        )


def test_promote_preserved_task_worktree_fails_when_reconciliation_is_blocked(
    monkeypatch,
    tmp_path: Path,
) -> None:
    primary = tmp_path / 'repo'
    source = tmp_path / 'repo-task-demo-handoff'
    blocked = _entry('task/demo-handoff-20260401-140000', worktree_path=source, execution_id='')
    blocked = blocked._replace(
        classification='review',
        reason_codes=('execution_reconciliation_required',),
    )
    monkeypatch.setattr(
        module,
        'reconcile_task_executions',
        lambda *args, **kwargs: SimpleNamespace(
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
