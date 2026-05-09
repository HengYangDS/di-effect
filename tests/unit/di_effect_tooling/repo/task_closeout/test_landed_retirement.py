"""Tests for di_effect_tooling.repo.task_closeout.landed_retirement."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.task_closeout.landed_retirement as module
from di_effect_tooling.repo.task_closeout.audit import TaskCloseoutAuditEntry

# ============================================================================
# Private Helpers
# ============================================================================


def _entry(branch_name: str) -> TaskCloseoutAuditEntry:
    return TaskCloseoutAuditEntry(
        branch_name=branch_name,
        branch_head='deadbeef',
        has_active_worktree=True,
        worktree_path=None,
        worktree_dirty=False,
        landed_in_primary=True,
        classification='ready_to_retire',
        branch_to_primary_unique_count=0,
        primary_to_branch_unique_count=0,
        reason_codes=(),
        recommended_command='retire',
        task_id='demo',
        execution_id='exec-1',
        replay_status='replayed',
    )


# ============================================================================
# Tests
# ============================================================================


def test_record_transition_forwards_resolved_transitions(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    primary = tmp_path / 'repo'
    worktree = tmp_path / 'repo-task-demo'
    calls = {}
    transitions = [
        {
            'id': 'transition.commit.repo.kernel',
            'stage': 'commit',
            'reuse_decision': 'extract',
            'subject_ids': ['repo.kernel'],
            'compaction_required': True,
        }
    ]

    def _fake_resolve(task_id: str, *, root: Path) -> object:
        calls['resolve'] = (task_id, root)
        return transitions

    def _fake_record(*args: object, **kwargs: object) -> object:
        calls['record'] = (args, kwargs)
        return {'execution_id': 'exec-1', 'disposition': kwargs['disposition']}

    monkeypatch.setattr(module, 'resolve_task_execution_transition_rows', _fake_resolve)
    monkeypatch.setattr(module, 'record_task_execution_state', _fake_record)

    module._record_transition(  # noqa: SLF001
        audit_entry=_entry('task/demo'),
        disposition='integrated',
        task_branch='task/demo',
        worktree_path=worktree,
        primary_root=primary,
        primary_branch='dev',
        replay_status='already_landed',
    )

    assert calls['resolve'] == ('demo', primary)
    assert calls['record'][0] == ('demo',)
    assert calls['record'][1]['explicit_execution_id'] == 'exec-1'
    assert calls['record'][1]['binding'].task_branch == 'task/demo'
    assert calls['record'][1]['binding'].checkout_root == str(worktree.resolve())
    assert calls['record'][1]['transitions'] == transitions
