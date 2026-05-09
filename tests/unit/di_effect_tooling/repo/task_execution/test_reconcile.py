"""Tests for di_effect_tooling.repo.task_execution.reconcile."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Optional

import pytest

import di_effect_tooling.repo.task_execution.reconcile as module
from di_effect_tooling.repo.task_closeout.audit import TaskCloseoutAuditEntry
from tests._namespace import TestNamespace

# ============================================================================
# Private Helpers
# ============================================================================


def _status(primary: Path) -> TestNamespace:
    return TestNamespace(
        expected_branch='dev',
        primary_worktree=TestNamespace(path=primary.resolve()),
    )


def _entry(
    branch_name: str,
    *,
    worktree_path: Path,
    worktree_dirty: bool,
    landed_in_primary: bool,
    task_id: str,
) -> TaskCloseoutAuditEntry:
    return TaskCloseoutAuditEntry(
        branch_name=branch_name,
        branch_head='deadbeef',
        has_active_worktree=True,
        worktree_path=worktree_path.resolve(),
        worktree_dirty=worktree_dirty,
        landed_in_primary=landed_in_primary,
        classification='review',
        branch_to_primary_unique_count=0,
        primary_to_branch_unique_count=0,
        reason_codes=('execution_reconciliation_required',),
        recommended_command='reconcile',
        task_id=task_id,
    )


# ============================================================================
# Tests
# ============================================================================


def test_reconcile_task_executions_materializes_active_execution(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    primary = tmp_path / 'repo'
    worktree = tmp_path / 'repo-task-demo'
    entry = _entry(
        'task/demo',
        worktree_path=worktree,
        worktree_dirty=True,
        landed_in_primary=False,
        task_id='demo',
    )
    calls = {}

    def _audit_task_closeout(*_args: object, **_kwargs: object) -> TestNamespace:
        return TestNamespace(
            primary_status=_status(primary),
            entries=(entry,),
        )

    monkeypatch.setattr(module, 'audit_task_closeout', _audit_task_closeout)

    def _fake_record(*args: object, **kwargs: object) -> Dict[str, str]:
        calls['record'] = (args, kwargs)
        return {
            'execution_id': 'exec-1',
            'disposition': 'active',
        }

    monkeypatch.setattr(module, 'record_task_execution_state', _fake_record)

    result = module.reconcile_task_executions(primary)

    assert len(result.reconciled_entries) == 1
    assert result.reconciled_entries[0].branch_name == 'task/demo'
    assert result.reconciled_entries[0].disposition == 'active'
    assert result.reconciled_entries[0].execution_id == 'exec-1'
    assert result.unchanged_entries == ()
    assert result.blocked_entries == ()
    assert calls['record'][0] == ('demo',)
    assert calls['record'][1]['disposition'] == 'active'
    assert calls['record'][1]['binding'].task_branch == 'task/demo'
    assert calls['record'][1]['binding'].checkout_root == str(worktree.resolve())
    assert calls['record'][1]['binding'].checkout_branch == 'task/demo'
    assert calls['record'][1]['binding'].checkout_kind == 'linked'
    assert calls['record'][1]['binding'].primary_root == str(primary.resolve())


def test_reconcile_task_executions_forwards_normalized_control_plane_transitions(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    primary = tmp_path / 'repo'
    worktree = tmp_path / 'repo-task-demo'
    entry = _entry(
        'task/demo',
        worktree_path=worktree,
        worktree_dirty=True,
        landed_in_primary=False,
        task_id='demo',
    )
    calls = {}

    def _audit_task_closeout(*_args: object, **_kwargs: object) -> TestNamespace:
        return TestNamespace(
            primary_status=_status(primary),
            entries=(entry,),
        )

    def _fake_load_control_plane_task_rows(
        root: Path, *, current_root: Optional[Path] = None
    ) -> Dict[str, Dict[str, object]]:
        calls['load'] = (root, current_root)
        return {
            'demo': {
                'transitions': [
                    {
                        'stage': 'commit',
                        'reuse_decision': 'extract',
                        'subject_ids': ['repo.kernel'],
                        'compaction_required': True,
                    }
                ]
            }
        }

    def _fake_record(*args: object, **kwargs: object) -> Dict[str, str]:
        calls['record'] = (args, kwargs)
        return {
            'execution_id': 'exec-1',
            'disposition': 'active',
        }

    monkeypatch.setattr(module, 'audit_task_closeout', _audit_task_closeout)
    monkeypatch.setattr(module, 'load_control_plane_task_rows', _fake_load_control_plane_task_rows)
    monkeypatch.setattr(module, 'record_task_execution_state', _fake_record)

    result = module.reconcile_task_executions(primary)

    assert len(result.reconciled_entries) == 1
    assert calls['load'] == (primary.resolve(), None)
    assert calls['record'][1]['transitions'] == [
        {
            'id': 'transition.commit.repo.kernel',
            'stage': 'commit',
            'reuse_decision': 'extract',
            'subject_ids': ['repo.kernel'],
            'compaction_required': True,
        }
    ]


def test_reconcile_task_executions_materializes_preserved_execution_for_landed_handoff(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    primary = tmp_path / 'repo'
    worktree = tmp_path / 'repo-task-demo-handoff'
    branch_name = 'task/demo-handoff-20260401-140000'
    entry = _entry(
        branch_name,
        worktree_path=worktree,
        worktree_dirty=True,
        landed_in_primary=True,
        task_id='demo',
    )
    calls = {}

    def _audit_task_closeout(*_args: object, **_kwargs: object) -> TestNamespace:
        return TestNamespace(
            primary_status=_status(primary),
            entries=(entry,),
        )

    monkeypatch.setattr(module, 'audit_task_closeout', _audit_task_closeout)

    def _fake_record(*args: object, **kwargs: object) -> Dict[str, str]:
        calls['record'] = (args, kwargs)
        return {
            'execution_id': 'exec-2',
            'disposition': 'preserved',
        }

    monkeypatch.setattr(module, 'record_task_execution_state', _fake_record)

    result = module.reconcile_task_executions(primary)

    assert len(result.reconciled_entries) == 1
    assert result.reconciled_entries[0].branch_name == branch_name
    assert result.reconciled_entries[0].disposition == 'preserved'
    assert result.reconciled_entries[0].execution_id == 'exec-2'
    assert calls['record'][0] == ('demo',)
    assert calls['record'][1]['disposition'] == 'preserved'
    assert calls['record'][1]['binding'].task_branch == branch_name
    assert calls['record'][1]['binding'].checkout_root == str(worktree.resolve())
    assert calls['record'][1]['binding'].primary_root == str(primary.resolve())


def test_reconcile_task_executions_blocks_ambiguous_top_rank_candidates(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    primary = tmp_path / 'repo'
    first = _entry(
        'task/demo-a',
        worktree_path=tmp_path / 'repo-task-demo-a',
        worktree_dirty=True,
        landed_in_primary=False,
        task_id='demo',
    )
    second = _entry(
        'task/demo-b',
        worktree_path=tmp_path / 'repo-task-demo-b',
        worktree_dirty=True,
        landed_in_primary=False,
        task_id='demo',
    )
    calls = []

    def _audit_task_closeout(*_args: object, **_kwargs: object) -> TestNamespace:
        return TestNamespace(
            primary_status=_status(primary),
            entries=(first, second),
        )

    def _record_task_execution_state(*args: object, **kwargs: object) -> None:
        calls.append((args, kwargs))

    monkeypatch.setattr(module, 'audit_task_closeout', _audit_task_closeout)
    monkeypatch.setattr(module, 'record_task_execution_state', _record_task_execution_state)

    result = module.reconcile_task_executions(primary)

    assert result.reconciled_entries == ()
    assert result.unchanged_entries == ()
    assert tuple(item.branch_name for item in result.blocked_entries) == (
        'task/demo-a',
        'task/demo-b',
    )
    assert calls == []
