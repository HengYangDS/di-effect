"""Tests for work-tracking task adapter helpers."""

# ============================================================================
# Imports
# ============================================================================

from types import SimpleNamespace

import pytest

from di_effect_core.exceptions.config import ConfigError
from di_effect_tooling.work_tracking import tasks

# ============================================================================
# Tests
# ============================================================================


def test_resolve_task_provider_defaults_to_decp2_adapter():
    assert tasks.resolve_task_provider() == 'decp2'


def test_provider_capabilities_for_decp2():
    payload = tasks.provider_capabilities('decp2')
    assert payload['provider'] == 'decp2'
    assert payload['state_supported'] is True
    assert payload['operation_supported'] is True
    assert tasks.state_supported('decp2') is True
    assert tasks.operation_supported('decp2') is True


def test_provider_capabilities_for_gitlab_adapter():
    payload = tasks.provider_capabilities('gitlab')
    assert payload['provider'] == 'gitlab'
    assert payload['state_supported'] is True
    assert payload['operation_supported'] is True
    assert tasks.state_supported('gitlab') is True
    assert tasks.operation_supported('gitlab') is True


def test_provider_capabilities_for_youtrack_adapter():
    payload = tasks.provider_capabilities('youtrack')
    assert payload['provider'] == 'youtrack'
    assert payload['state_supported'] is True
    assert payload['operation_supported'] is True
    assert tasks.state_supported('youtrack') is True
    assert tasks.operation_supported('youtrack') is True


def test_load_work_item_state_returns_tasks_and_metadata(monkeypatch):
    monkeypatch.setattr(
        tasks,
        '_load_decp2_state_impl',
        lambda: ({'task-1': {'status': 'next'}}, {'ignored': True}),
    )

    rows, meta = tasks.load_work_item_state('decp2')
    assert rows == {'task-1': {'status': 'next'}}
    assert meta['provider'] == 'decp2'
    assert meta['state_source'] == 'decp2-events'
    assert isinstance(meta.get('capabilities'), dict)


def test_load_work_item_state_for_gitlab(monkeypatch):
    monkeypatch.setattr(
        tasks,
        '_load_gitlab_state_impl',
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


def test_load_work_item_state_for_youtrack(monkeypatch):
    monkeypatch.setattr(
        tasks,
        '_load_youtrack_state_impl',
        lambda: (
            {'task-3': {'status': 'next', 'id': '2-10'}},
            {'issues_scanned': 5, 'tasks_indexed': 1},
        ),
    )
    rows, meta = tasks.load_work_item_state('youtrack')
    assert rows == {'task-3': {'status': 'next', 'id': '2-10'}}
    assert meta['provider'] == 'youtrack'
    assert meta['state_source'] == 'youtrack-issues'
    assert int(meta.get('issues_scanned') or 0) == 5


def test_load_work_item_state_for_gitlab_captures_adapter_error(monkeypatch):
    def _boom():
        raise ConfigError('missing env', key='provider')

    monkeypatch.setattr(tasks, '_make_gitlab_client', _boom)
    rows, meta = tasks.load_work_item_state('gitlab')
    assert rows == {}
    assert 'state_error' in meta


def test_load_work_item_state_for_youtrack_captures_adapter_error(monkeypatch):
    def _boom():
        raise ConfigError('missing env', key='provider')

    monkeypatch.setattr(tasks, '_make_youtrack_client', _boom)
    rows, meta = tasks.load_work_item_state('youtrack')
    assert rows == {}
    assert 'state_error' in meta


def test_create_work_item_dispatches_to_decp2(monkeypatch):
    called = {'task_id': ''}

    def _fake_add(payload: SimpleNamespace) -> int:
        called['task_id'] = str(payload.task_id)
        return 0

    monkeypatch.setattr(tasks, '_run_task_add_impl', _fake_add)
    payload = SimpleNamespace(task_id='task-42')
    result = tasks.create_work_item(payload, provider='decp2')

    assert result == 0
    assert called['task_id'] == 'task-42'


def test_create_update_transition_dispatch_to_gitlab(monkeypatch):
    create_calls = {'count': 0}
    update_calls = {'count': 0}
    move_calls = {'count': 0}
    monkeypatch.setattr(
        tasks,
        '_run_gitlab_task_add_impl',
        lambda payload: create_calls.__setitem__('count', create_calls['count'] + 1) or 0,
    )
    monkeypatch.setattr(
        tasks,
        '_run_gitlab_task_update_impl',
        lambda payload: update_calls.__setitem__('count', update_calls['count'] + 1) or 0,
    )
    monkeypatch.setattr(
        tasks,
        '_run_gitlab_task_move_impl',
        lambda payload: move_calls.__setitem__('count', move_calls['count'] + 1) or 0,
    )
    payload = SimpleNamespace(task_id='task-77')
    assert tasks.create_work_item(payload, provider='gitlab') == 0
    assert tasks.update_work_item(payload, provider='gitlab') == 0
    assert tasks.transition_work_item(payload, provider='gitlab') == 0
    assert create_calls['count'] == 1
    assert update_calls['count'] == 1
    assert move_calls['count'] == 1


def test_create_update_transition_dispatch_to_youtrack(monkeypatch):
    create_calls = {'count': 0}
    update_calls = {'count': 0}
    move_calls = {'count': 0}
    monkeypatch.setattr(
        tasks,
        '_run_youtrack_task_add_impl',
        lambda payload: create_calls.__setitem__('count', create_calls['count'] + 1) or 0,
    )
    monkeypatch.setattr(
        tasks,
        '_run_youtrack_task_update_impl',
        lambda payload: update_calls.__setitem__('count', update_calls['count'] + 1) or 0,
    )
    monkeypatch.setattr(
        tasks,
        '_run_youtrack_task_move_impl',
        lambda payload: move_calls.__setitem__('count', move_calls['count'] + 1) or 0,
    )
    payload = SimpleNamespace(task_id='task-88')
    assert tasks.create_work_item(payload, provider='youtrack') == 0
    assert tasks.update_work_item(payload, provider='youtrack') == 0
    assert tasks.transition_work_item(payload, provider='youtrack') == 0
    assert create_calls['count'] == 1
    assert update_calls['count'] == 1
    assert move_calls['count'] == 1


def test_update_and_transition_dispatch_to_decp2(monkeypatch):
    update_calls = {'count': 0}
    move_calls = {'count': 0}

    monkeypatch.setattr(
        tasks,
        '_run_task_update_impl',
        lambda payload: update_calls.__setitem__('count', update_calls['count'] + 1) or 0,
    )
    monkeypatch.setattr(
        tasks,
        '_run_task_move_impl',
        lambda payload: move_calls.__setitem__('count', move_calls['count'] + 1) or 0,
    )

    payload = SimpleNamespace(task_id='task-99')
    assert tasks.update_work_item(payload, provider='decp2') == 0
    assert tasks.transition_work_item(payload, provider='decp2') == 0
    assert update_calls['count'] == 1
    assert move_calls['count'] == 1


def test_make_gitlab_client_requires_configured_environment(monkeypatch):
    monkeypatch.delenv('DI_EFFECT_GITLAB_URL', raising=False)
    monkeypatch.delenv('DI_EFFECT_GITLAB_TOKEN', raising=False)
    monkeypatch.delenv('DI_EFFECT_GITLAB_PROJECT_ID', raising=False)
    with pytest.raises(ConfigError, match='Task adapter provider environment is missing'):
        tasks._make_gitlab_client()  # noqa: SLF001


def test_gitlab_operation_returns_nonzero_on_adapter_error(monkeypatch):
    def _boom():
        raise ConfigError('missing env', key='provider')

    monkeypatch.setattr(tasks, '_make_gitlab_client', _boom)
    assert tasks.create_work_item(SimpleNamespace(task_id='x'), provider='gitlab') == 1


def test_youtrack_operation_returns_nonzero_on_adapter_error(monkeypatch):
    def _boom():
        raise ConfigError('missing env', key='provider')

    monkeypatch.setattr(tasks, '_make_youtrack_client', _boom)
    assert tasks.create_work_item(SimpleNamespace(task_id='x'), provider='youtrack') == 1


def test_task_adapter_rejects_unsupported_provider():
    with pytest.raises(ConfigError, match='Unsupported work provider'):
        tasks.create_work_item(SimpleNamespace(task_id='x'), provider='unsupported-provider')
