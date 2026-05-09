"""Tests for DolphinScheduler control-plane client helpers."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_orchestration.platforms.dolphinscheduler_control as module
from tests._json import parse_json_document_text

# ============================================================================
# Tests
# ============================================================================


def test_normalize_definition_task_defaults_projects_runtime_defaults() -> None:
    definition = {
        'name': 'etl',
        'taskDefinitionJson': '[{"code":1,"name":"extract","timeout":0}]',
    }

    normalized = module.normalize_definition_task_defaults(
        definition,
        project_code=42,
        user_id=7,
    )

    tasks = parse_json_document_text(normalized['taskDefinitionJson'])
    assert tasks[0]['projectCode'] == 42
    assert tasks[0]['userId'] == 7
    assert tasks[0]['workerGroup'] == 'default'
    assert tasks[0]['timeoutFlag'] == 'CLOSE'
    assert tasks[0]['taskExecuteType'] == 'BATCH'
    assert tasks[0]['taskPriority'] == 'MEDIUM'


def test_dolphinscheduler_control_client_register_definition_runs_publish_cycle(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls = {}
    definition = {
        'name': 'etl',
        'description': '',
        'globalParams': '[]',
        'locations': '[]',
        'timeout': 0,
        'taskRelationJson': '[]',
        'taskDefinitionJson': '[]',
        'executionType': 'PARALLEL',
    }

    monkeypatch.setattr(module, '_login', lambda *_args, **_kwargs: 'session-1')
    monkeypatch.setattr(module, '_ensure_project', lambda *_args, **_kwargs: 42)
    monkeypatch.setattr(module, '_get_user_info', lambda *_args, **_kwargs: {'id': 7})

    def _normalize_definition(
        definition_value: object, *, project_code: object, user_id: object
    ) -> object:
        calls['normalize'] = {
            'project_code': project_code,
            'user_id': user_id,
        }
        return dict(definition_value)

    monkeypatch.setattr(module, 'normalize_definition_task_defaults', _normalize_definition)
    monkeypatch.setattr(module, '_find_process_definition', lambda *_args, **_kwargs: None)
    monkeypatch.setattr(module, '_create_or_update_definition', lambda *_args, **_kwargs: 314)
    monkeypatch.setattr(
        module,
        '_release_definition',
        lambda *_args, **_kwargs: calls.setdefault('released', True),
    )
    monkeypatch.setattr(
        module,
        '_start_process_instance',
        lambda *_args, **_kwargs: {'code': 0, 'msg': 'started'},
    )

    summary = module.DolphinSchedulerControlClient(
        base_url='http://localhost:12345',
        username='admin',
        password='secret',
    ).register_definition(
        project_name='demo',
        project_description='di-effect demo',
        definition=definition,
        process_name='etl',
        auto_start=True,
    )

    assert calls['normalize'] == {'project_code': 42, 'user_id': 7}
    assert calls['released'] is True
    assert summary == {
        'definition_name': 'etl',
        'project_code': 42,
        'process_code': 314,
        'start': {'code': 0, 'msg': 'started'},
    }
