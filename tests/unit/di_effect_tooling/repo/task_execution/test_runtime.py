"""Tests for di_effect_tooling.repo.task_execution transitions and store."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict

import pytest

import di_effect_tooling.repo.task_execution.transitions as execution_transitions
from di_effect_tooling.repo.task_execution.binding import TaskExecutionBinding
from di_effect_tooling.repo.task_execution.store.paths import TaskExecutionStorePaths
from di_effect_tooling.repo.task_execution.store.registry import current_executions_by_task
from di_effect_tooling.repo.task_execution.store.registry import execution_registry_lock_path
from di_effect_tooling.repo.task_execution.store.registry import execution_registry_path
from di_effect_tooling.repo.task_execution.store.registry import load_executions
from tests._json import load_json_mapping_file
from tests._json import write_json_mapping_file

# ============================================================================
# Private Helpers
# ============================================================================


def _load_execution_record(path: Path, task_id: str) -> Dict[str, object]:
    payload = load_json_mapping_file(path)
    for record in payload.get('executions', {}).values():
        if record.get('task_id') == task_id:
            return dict(record)
    message = f'Missing execution record for {task_id}'
    raise AssertionError(message)


# ============================================================================
# Tests
# ============================================================================


def test_record_task_execution_state_derives_transition_capsule_for_active_execution(
    tmp_path: Path,
) -> None:
    registry_path = tmp_path / 'executions.json'
    lock_path = tmp_path / '.lock'

    record = execution_transitions.record_task_execution_state(
        'task-1',
        disposition='active',
        binding=TaskExecutionBinding(
            task_branch='task/task-1',
            agent_id='agent-1',
            checkout_root=str((tmp_path / 'checkout').resolve()),
            checkout_branch='task/task-1',
            checkout_kind='linked',
            primary_root=str((tmp_path / 'primary').resolve()),
            primary_expected_branch='dev',
            expected_checkout_root=str((tmp_path / 'checkout').resolve()),
        ),
        transitions=[
            {
                'stage': 'commit',
                'reuse_decision': 'extract',
                'subject_ids': ['repo.kernel'],
                'compaction_required': True,
            }
        ],
        store=TaskExecutionStorePaths(
            registry_path=registry_path,
            lock_path=lock_path,
        ),
    )

    assert record is not None
    assert record['disposition'] == 'active'
    assert record['transition_capsule']['subject_kind'] == 'task'
    assert record['transition_capsule']['subject_id'] == 'task-1'
    assert record['transition_capsule']['actor_id'] == 'agent-1'
    assert record['transition_capsule']['task_branch'] == 'task/task-1'
    assert record['transition_capsule']['execution_disposition'] == 'active'
    assert record['transition_capsule']['checkout_root'] == str((tmp_path / 'checkout').resolve())
    assert record['transitions'] == [
        {
            'id': 'transition.commit.repo.kernel',
            'stage': 'commit',
            'reuse_decision': 'extract',
            'compaction_required': True,
            'subject_ids': ['repo.kernel'],
        }
    ]

    stored = _load_execution_record(registry_path, 'task-1')
    assert stored['execution_id'] == record['execution_id']
    assert stored['transition_capsule']['subject_id'] == 'task-1'
    assert stored['transition_capsule']['execution_disposition'] == 'active'
    assert stored['transitions'] == record['transitions']
    assert 'agent_id' not in stored
    assert 'task_branch' not in stored
    assert 'checkout_root' not in stored
    assert 'checkout_branch' not in stored


def test_task_execution_transitions_expose_only_the_canonical_write_api() -> None:
    assert callable(execution_transitions.record_task_execution_state)
    assert not hasattr(execution_transitions, 'bind_task_execution')
    assert not hasattr(execution_transitions, 'record_task_handoff')
    assert not hasattr(execution_transitions, 'release_task_execution')


def test_record_task_execution_state_prefers_transition_capsule_as_execution_semantic_center(
    tmp_path: Path,
) -> None:
    registry_path = tmp_path / 'executions.json'
    lock_path = tmp_path / '.lock'

    record = execution_transitions.record_task_execution_state(
        'task-1',
        disposition='handoff',
        handoff_json_ref='control_plane/handoffs/task-1.json',
        transition_capsule={
            'subject_kind': 'task',
            'subject_id': 'task-1',
            'actor_id': 'agent-1',
            'execution_id': 'exec-1',
            'execution_disposition': 'handoff',
            'next_action': 'capsule-next-action',
            'rollback_hint': 'Resume from capsule.',
        },
        binding=TaskExecutionBinding(
            task_branch='task/task-1',
            agent_id='agent-1',
            checkout_root=str((tmp_path / 'checkout').resolve()),
            checkout_branch='task/task-1',
            checkout_kind='linked',
        ),
        explicit_execution_id='exec-1',
        store=TaskExecutionStorePaths(
            registry_path=registry_path,
            lock_path=lock_path,
        ),
    )

    assert record['execution_id'] == 'exec-1'
    assert record['transition_capsule']['subject_kind'] == 'task'
    assert record['transition_capsule']['subject_id'] == 'task-1'
    assert record['transition_capsule']['next_action'] == 'capsule-next-action'
    assert record['transition_capsule']['execution_disposition'] == 'handoff'
    assert record['transition_capsule']['recovery_commands'] == ['capsule-next-action']
    assert record['transition_capsule']['updated']

    stored = _load_execution_record(registry_path, 'task-1')
    assert stored['handoff_json_ref'] == 'control_plane/handoffs/task-1.json'
    assert stored['transition_capsule']['execution_id'] == 'exec-1'
    assert 'agent_id' not in stored
    assert 'task_branch' not in stored


def test_load_executions_keeps_empty_handoff_json_ref_when_locator_is_absent(
    tmp_path: Path,
) -> None:
    registry_path = tmp_path / 'executions.json'
    write_json_mapping_file(
        registry_path,
        {
            'executions': {
                'exec-1': {
                    'execution_id': 'exec-1',
                    'task_id': 'task-1',
                    'created': '2099-01-01T00:00:00Z',
                    'updated': '2099-01-01T00:00:00Z',
                    'disposition': 'handoff',
                }
            }
        },
        sort_keys=False,
    )

    executions = load_executions(registry_path=registry_path)

    assert executions['exec-1']['handoff_json_ref'] == ''


def test_current_executions_by_task_prefers_mutable_state_and_skips_retired(
    tmp_path: Path,
) -> None:
    registry_path = tmp_path / 'executions.json'
    write_json_mapping_file(
        registry_path,
        {
            'executions': {
                'exec-1': {
                    'execution_id': 'exec-1',
                    'task_id': 'task-1',
                    'created': '2099-01-01T00:00:00Z',
                    'updated': '2099-01-01T00:00:00Z',
                    'disposition': 'sealed',
                },
                'exec-2': {
                    'execution_id': 'exec-2',
                    'task_id': 'task-1',
                    'created': '2099-01-02T00:00:00Z',
                    'updated': '2099-01-02T00:00:00Z',
                    'disposition': 'handoff',
                },
                'exec-3': {
                    'execution_id': 'exec-3',
                    'task_id': 'task-2',
                    'created': '2099-01-03T00:00:00Z',
                    'updated': '2099-01-03T00:00:00Z',
                    'disposition': 'retired',
                },
            }
        },
        sort_keys=False,
    )

    current = current_executions_by_task(registry_path=registry_path)

    assert tuple(current) == ('task-1',)
    assert current['task-1']['execution_id'] == 'exec-2'
    assert current['task-1']['disposition'] == 'handoff'
    assert current['task-1']['task_id'] == 'task-1'
    assert current['task-1']['transition_capsule']['subject_id'] == 'task-1'
    assert current['task-1']['transition_capsule']['execution_id'] == 'exec-2'
    assert current['task-1']['transition_capsule']['execution_disposition'] == 'handoff'
    assert current['task-1']['transition_capsule']['updated'] == '2099-01-02T00:00:00Z'


def test_current_executions_by_task_falls_back_to_latest_non_mutable_execution(
    tmp_path: Path,
) -> None:
    registry_path = tmp_path / 'executions.json'
    write_json_mapping_file(
        registry_path,
        {
            'executions': {
                'exec-1': {
                    'execution_id': 'exec-1',
                    'task_id': 'task-1',
                    'created': '2099-01-01T00:00:00Z',
                    'updated': '2099-01-01T00:00:00Z',
                    'disposition': 'sealed',
                },
                'exec-2': {
                    'execution_id': 'exec-2',
                    'task_id': 'task-1',
                    'created': '2099-01-03T00:00:00Z',
                    'updated': '2099-01-03T00:00:00Z',
                    'disposition': 'retired',
                },
            }
        },
        sort_keys=False,
    )

    current = current_executions_by_task(registry_path=registry_path)

    assert current['task-1']['execution_id'] == 'exec-1'
    assert current['task-1']['disposition'] == 'sealed'


def test_execution_registry_paths_follow_control_plane_dir_override(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    shared_control_plane_dir = tmp_path / 'shared-control-plane'
    monkeypatch.setenv('CONTROL_PLANE_RUNTIME_DIR', str(shared_control_plane_dir))

    assert execution_registry_path(tmp_path / 'checkout') == (
        shared_control_plane_dir / 'executions.json'
    )
    assert execution_registry_lock_path(tmp_path / 'checkout') == (
        shared_control_plane_dir / '.lock'
    )
