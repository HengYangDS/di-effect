"""Tests for work-tracking task routing helpers."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_tooling.work_tracking.tasks.control_plane as control_plane_tasks
import di_effect_tooling.work_tracking.tasks.routing as tasks
import di_effect_tooling.work_tracking.tasks.routing as tasks_routing_module
from di_effect_core.exceptions.configuration.config import ConfigError
from di_effect_tooling.repo.work_tracking.policy import WORK_TRACKING_DEFAULT_PROVIDER
from tests._namespace import TestNamespace

# ============================================================================
# Tests
# ============================================================================


def test_resolve_task_provider_defaults_to_policy_provider() -> None:
    assert tasks.resolve_task_provider() == WORK_TRACKING_DEFAULT_PROVIDER


def test_provider_capabilities_for_control_plane() -> None:
    payload = tasks.provider_capabilities('control_plane')
    assert payload['provider'] == 'control_plane'
    assert payload['state_supported'] is True
    assert payload['operation_supported'] is True
    assert tasks.state_supported('control_plane') is True
    assert tasks.operation_supported('control_plane') is True


def test_provider_capabilities_for_gitlab_adapter() -> None:
    payload = tasks.provider_capabilities('gitlab')
    assert payload['provider'] == 'gitlab'
    assert payload['state_supported'] is True
    assert payload['operation_supported'] is True
    assert tasks.state_supported('gitlab') is True
    assert tasks.operation_supported('gitlab') is True


def test_load_work_item_state_returns_tasks_and_metadata(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        tasks_routing_module.control_plane,
        'load_control_plane_state',
        lambda: ({'task-1': {'status': 'next'}}, {'ignored': True}),
    )

    rows, meta = tasks.load_work_item_state('control_plane')
    assert rows == {'task-1': {'status': 'next'}}
    assert meta['provider'] == 'control_plane'
    assert meta['state_source'] == 'control_plane-events'
    assert meta['ignored'] is True
    assert isinstance(meta.get('capabilities'), dict)


def test_load_work_item_state_for_gitlab(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        tasks_routing_module.gitlab_provider,
        'load_gitlab_state',
        lambda: (
            {'task-2': {'status': 'done', 'iid': 12}},
            {'issues_scanned': 3, 'tasks_indexed': 1},
        ),
    )
    rows, meta = tasks.load_work_item_state('gitlab')
    assert rows == {'task-2': {'status': 'done', 'iid': 12}}
    assert meta['provider'] == 'gitlab'
    assert meta['state_source'] == 'gitlab-issues'
    assert int(meta.get('issues_scanned') or 0) == 3
    assert int(meta.get('tasks_indexed') or 0) == 1


def test_load_control_plane_state_returns_metadata_dict(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        control_plane_tasks,
        '_resolve_callable',
        lambda *, module_path, callable_name: {
            (
                'di_effect_cli.control_plane.state.storage.events',
                'load_events',
            ): lambda: ['event-1'],
            (
                'di_effect_cli.control_plane.state.storage.tasks',
                'build_state',
            ): lambda events: (
                {'task-1': {'status': 'next'}},
                [{'type': 'note', 'events': events}],
            ),
        }[(module_path, callable_name)],
    )

    rows, metadata = control_plane_tasks.load_control_plane_state()

    assert rows == {'task-1': {'status': 'next'}}
    assert metadata == {'notes': [{'type': 'note', 'events': ['event-1']}]}


def test_create_work_item_dispatches_to_control_plane(monkeypatch: pytest.MonkeyPatch) -> None:
    called = {'task_id': ''}

    def _fake_add(payload: TestNamespace) -> int:
        called['task_id'] = str(payload.task_id)
        return 0

    monkeypatch.setattr(tasks_routing_module.control_plane, 'run_task_add', _fake_add)
    payload = TestNamespace(task_id='task-42')
    result = tasks.create_work_item(payload, provider='control_plane')

    assert result == 0
    assert called['task_id'] == 'task-42'


def test_create_update_transition_dispatch_to_gitlab(monkeypatch: pytest.MonkeyPatch) -> None:
    create_calls = {'count': 0}
    update_calls = {'count': 0}
    move_calls = {'count': 0}
    monkeypatch.setattr(
        tasks_routing_module.gitlab_provider,
        'run_gitlab_task_add',
        lambda payload: create_calls.__setitem__('count', create_calls['count'] + 1) or 0,
    )
    monkeypatch.setattr(
        tasks_routing_module.gitlab_provider,
        'run_gitlab_task_update',
        lambda payload: update_calls.__setitem__('count', update_calls['count'] + 1) or 0,
    )
    monkeypatch.setattr(
        tasks_routing_module.gitlab_provider,
        'run_gitlab_task_move',
        lambda payload: move_calls.__setitem__('count', move_calls['count'] + 1) or 0,
    )
    payload = TestNamespace(task_id='task-77')
    assert tasks.create_work_item(payload, provider='gitlab') == 0
    assert tasks.update_work_item(payload, provider='gitlab') == 0
    assert tasks.transition_work_item(payload, provider='gitlab') == 0
    assert create_calls['count'] == 1
    assert update_calls['count'] == 1
    assert move_calls['count'] == 1


def test_update_and_transition_dispatch_to_control_plane(monkeypatch: pytest.MonkeyPatch) -> None:
    update_calls = {'count': 0}
    move_calls = {'count': 0}

    monkeypatch.setattr(
        tasks_routing_module.control_plane,
        'run_task_update',
        lambda payload: update_calls.__setitem__('count', update_calls['count'] + 1) or 0,
    )
    monkeypatch.setattr(
        tasks_routing_module.control_plane,
        'run_task_move',
        lambda payload: move_calls.__setitem__('count', move_calls['count'] + 1) or 0,
    )

    payload = TestNamespace(task_id='task-99')
    assert tasks.update_work_item(payload, provider='control_plane') == 0
    assert tasks.transition_work_item(payload, provider='control_plane') == 0
    assert update_calls['count'] == 1
    assert move_calls['count'] == 1


def test_task_adapter_rejects_unsupported_provider() -> None:
    with pytest.raises(ConfigError, match='Unsupported work provider'):
        tasks.create_work_item(TestNamespace(task_id='x'), provider='unsupported-provider')
