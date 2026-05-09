"""Tests for di_effect_tooling.repo.task_closeout.landed_retirement."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.task_closeout.landed_retirement as module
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
    branch_name: str,
    *,
    worktree_path: Path,
    worktree_dirty: bool,
    classification: str,
    execution_id: str = 'exec-1',
) -> TaskCloseoutAuditEntry:
    return TaskCloseoutAuditEntry(
        branch_name=branch_name,
        branch_head='deadbeef',
        has_active_worktree=True,
        worktree_path=worktree_path.resolve(),
        worktree_dirty=worktree_dirty,
        landed_in_primary=True,
        classification=classification,
        branch_to_primary_unique_count=0,
        primary_to_branch_unique_count=0,
        reason_codes=(),
        recommended_command='retire',
        task_id='demo',
        execution_id=execution_id,
        execution_task_branch=branch_name,
        execution_disposition='active',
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


def test_retire_landed_task_worktree_preserves_dirty_local_state(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    primary = tmp_path / 'repo'
    source = tmp_path / 'repo-task-demo'
    preserved = tmp_path / 'repo-task-demo-handoff'
    entry = _entry(
        'task/demo',
        worktree_path=source,
        worktree_dirty=True,
        classification='active_local_state',
    )
    archive_root = tmp_path / 'archive'
    calls = {'order': []}
    retirement_result = TestNamespace(
        branch_name='task/demo',
        worktree_path=source.resolve(),
        archive_result=TestNamespace(
            primary_status=primary_status(primary, primary),
            archive_root=archive_root.resolve(),
            archived_refs=(TestNamespace(branch_name='task/demo', deleted=True),),
        ),
    )
    handoff_result = TestNamespace(
        source_status=primary_status(primary, primary),
        source_branch='task/demo',
        source_worktree_path=source.resolve(),
        task_branch='task/demo-handoff-20260407-120000',
        worktree_path=preserved.resolve(),
        bootstrap=_bootstrap(primary, 'task/demo-handoff-20260407-120000', preserved),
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
        'retire_task_worktree',
        lambda *args, **kwargs: (_ for _ in ()).throw(
            AssertionError('clean retirement should not run')
        ),
    )
    monkeypatch.setattr(
        module,
        'record_task_execution_state',
        lambda *args, **kwargs: calls.setdefault('record', (args, kwargs)),
    )

    result = module.retire_landed_task_worktree(
        primary,
        source_branch='demo',
        current_root=primary,
        delete=True,
    )

    assert calls['order'] == ['reconcile', 'audit']
    assert calls['handoff'][1]['source_branch'] == 'task/demo'
    assert calls['handoff'][1]['drop_source'] is True
    assert calls['handoff'][1]['retire_source'] is True
    assert calls['handoff'][1]['delete'] is True
    assert calls['record'][0] == ('demo',)
    assert calls['record'][1]['disposition'] == 'preserved'
    assert calls['record'][1]['binding'].task_branch == 'task/demo-handoff-20260407-120000'
    assert calls['record'][1]['binding'].checkout_root == str(preserved.resolve())
    assert calls['record'][1]['replay'].status == entry.replay_status
    assert calls['record'][1]['explicit_execution_id'] == 'exec-1'
    assert result.preserved_branch == 'task/demo-handoff-20260407-120000'
    assert result.preserved_worktree_path == preserved.resolve()


def test_retire_landed_task_worktree_retires_clean_worktree(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    primary = tmp_path / 'repo'
    source = tmp_path / 'repo-task-demo'
    entry = _entry(
        'task/demo',
        worktree_path=source,
        worktree_dirty=False,
        classification='ready_to_retire',
    )
    archive_root = tmp_path / 'archive'
    calls = {'order': []}
    retirement_result = TestNamespace(
        branch_name='task/demo',
        worktree_path=source.resolve(),
        archive_result=TestNamespace(
            primary_status=primary_status(primary, primary),
            archive_root=archive_root.resolve(),
            archived_refs=(TestNamespace(branch_name='task/demo', deleted=False),),
        ),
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
    monkeypatch.setattr(
        module,
        'handoff_dirty_task_worktree',
        lambda *args, **kwargs: (_ for _ in ()).throw(
            AssertionError('dirty handoff should not run')
        ),
    )

    def _fake_retire_task_worktree(*args: object, **kwargs: object) -> object:
        calls['retire'] = (args, kwargs)
        return retirement_result

    monkeypatch.setattr(module, 'retire_task_worktree', _fake_retire_task_worktree)
    monkeypatch.setattr(
        module,
        'record_task_execution_state',
        lambda *args, **kwargs: calls.setdefault('record', (args, kwargs)),
    )

    result = module.retire_landed_task_worktree(
        primary,
        source_branch='demo',
        current_root=primary,
    )

    assert calls['order'] == ['reconcile', 'audit']
    assert calls['retire'][1]['branch_name'] == 'task/demo'
    assert calls['record'][0] == ('demo',)
    assert calls['record'][1]['disposition'] == 'integrated'
    assert calls['record'][1]['binding'].task_branch == 'task/demo'
    assert calls['record'][1]['replay'].status == 'already_landed'
    assert result.preserved_branch == ''


def test_retire_landed_task_worktree_fails_when_reconciliation_is_blocked(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    primary = tmp_path / 'repo'
    blocked = _entry(
        'task/demo',
        worktree_path=tmp_path / 'repo-task-demo',
        worktree_dirty=True,
        classification='review',
        execution_id='',
    )
    blocked = evolve(blocked, reason_codes=('execution_reconciliation_required',))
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
        module.retire_landed_task_worktree(
            primary,
            source_branch='demo',
            current_root=primary,
        )
