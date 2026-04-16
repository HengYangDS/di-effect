"""Tests for di_effect_tooling.repo.task_execution."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Any
from typing import Dict

import di_effect_tooling.repo.task_execution as execution_runtime
from tests._json import load_json_mapping_file
from tests._json import write_json_mapping_file

# ============================================================================
# Helpers
# ============================================================================


def _load_execution_record(path: Path, task_id: str) -> Dict[str, Any]:
    payload = load_json_mapping_file(path)
    for record in payload.get('executions', {}).values():
        if record.get('task_id') == task_id:
            return dict(record)
    message = 'Missing execution record for {0}'.format(task_id)
    raise AssertionError(message)


# ============================================================================
# Tests
# ============================================================================


def test_record_task_execution_state_derives_transition_capsule_for_active_execution(
    tmp_path: Path,
) -> None:
    registry_path = tmp_path / 'executions.json'
    lock_path = tmp_path / '.lock'

    record = execution_runtime.record_task_execution_state(
        'task-1',
        disposition='active',
        task_branch='task/task-1',
        agent_id='agent-1',
        checkout_root=str((tmp_path / 'checkout').resolve()),
        checkout_branch='task/task-1',
        checkout_kind='linked',
        primary_root=str((tmp_path / 'primary').resolve()),
        primary_expected_branch='dev',
        expected_checkout_root=str((tmp_path / 'checkout').resolve()),
        registry_path=registry_path,
        lock_path=lock_path,
    )

    assert record is not None
    assert record['disposition'] == 'active'
    assert record['transition_capsule']['subject_kind'] == 'task'
    assert record['transition_capsule']['subject_id'] == 'task-1'
    assert record['transition_capsule']['actor_id'] == 'agent-1'
    assert record['transition_capsule']['task_branch'] == 'task/task-1'
    assert record['transition_capsule']['execution_disposition'] == 'active'
    assert record['transition_capsule']['checkout_root'] == str((tmp_path / 'checkout').resolve())
    assert 'handoff_next_action' not in record
    assert 'handoff_updated' not in record

    stored = _load_execution_record(registry_path, 'task-1')
    assert stored['execution_id'] == record['execution_id']
    assert stored['transition_capsule']['subject_id'] == 'task-1'
    assert stored['transition_capsule']['execution_disposition'] == 'active'
    assert 'agent_id' not in stored
    assert 'task_branch' not in stored
    assert 'checkout_root' not in stored
    assert 'checkout_branch' not in stored


def test_record_task_handoff_prefers_transition_capsule_as_execution_semantic_center(
    tmp_path: Path,
) -> None:
    registry_path = tmp_path / 'executions.json'
    lock_path = tmp_path / '.lock'

    record = execution_runtime.record_task_handoff(
        'task-1',
        agent_id='agent-1',
        handoff_json_ref='agents/handoffs/task-1.json',
        transition_capsule={
            'subject_kind': 'task',
            'subject_id': 'task-1',
            'actor_id': 'agent-1',
            'execution_id': 'exec-1',
            'execution_disposition': 'handoff',
            'next_action': 'capsule-next-action',
            'rollback_hint': 'Resume from capsule.',
        },
        task_branch='task/task-1',
        checkout_root=str((tmp_path / 'checkout').resolve()),
        checkout_branch='task/task-1',
        checkout_kind='linked',
        explicit_execution_id='exec-1',
        registry_path=registry_path,
        lock_path=lock_path,
    )

    assert record['execution_id'] == 'exec-1'
    assert record['transition_capsule']['subject_kind'] == 'task'
    assert record['transition_capsule']['subject_id'] == 'task-1'
    assert record['transition_capsule']['next_action'] == 'capsule-next-action'
    assert record['transition_capsule']['execution_disposition'] == 'handoff'
    assert record['transition_capsule']['recovery_commands'] == ['capsule-next-action']
    assert record['transition_capsule']['updated']
    assert 'handoff_next_action' not in record
    assert 'handoff_updated' not in record

    stored = _load_execution_record(registry_path, 'task-1')
    assert stored['handoff_json_ref'] == 'agents/handoffs/task-1.json'
    assert stored['transition_capsule']['execution_id'] == 'exec-1'
    assert 'handoff_next_action' not in stored
    assert 'handoff_updated' not in stored
    assert 'agent_id' not in stored
    assert 'task_branch' not in stored


def test_load_executions_derives_handoff_json_ref_from_legacy_markdown_ref(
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
                    'handoff_ref': 'agents/handoffs/task-1.md',
                }
            }
        },
        sort_keys=False,
    )

    executions = execution_runtime.load_executions(registry_path=registry_path)

    assert executions['exec-1']['handoff_json_ref'] == 'agents/handoffs/task-1.json'
    assert 'handoff_ref' not in executions['exec-1']


def test_execution_registry_paths_follow_agents_dir_override(
    monkeypatch,
    tmp_path: Path,
) -> None:
    shared_agents_dir = tmp_path / 'shared-agents'
    monkeypatch.setenv('AGENTS_DIR', str(shared_agents_dir))

    assert execution_runtime.execution_registry_path(tmp_path / 'checkout') == (
        shared_agents_dir / 'executions.json'
    )
    assert execution_runtime.execution_registry_lock_path(tmp_path / 'checkout') == (
        shared_agents_dir / '.lock'
    )
