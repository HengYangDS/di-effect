"""Tests for work-tracking task adapter helpers."""

# ============================================================================
# Imports
# ============================================================================

from types import SimpleNamespace

import pytest

import di_effect_tooling.work_tracking.tasks as tasks
from di_effect_core.exceptions.config import ConfigError
from di_effect_tooling.repo.work_tracking_policy import WORK_TRACKING_DEFAULT_PROVIDER

# ============================================================================
# Tests
# ============================================================================


def test_resolve_task_provider_defaults_to_policy_provider():
    assert tasks.resolve_task_provider() == WORK_TRACKING_DEFAULT_PROVIDER


def test_provider_capabilities_for_control_plane():
    payload = tasks.provider_capabilities('control_plane')
    assert payload['provider'] == 'control_plane'
    assert payload['state_supported'] is True
    assert payload['operation_supported'] is True
    assert tasks.state_supported('control_plane') is True
    assert tasks.operation_supported('control_plane') is True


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
        '_load_control_plane_state_impl',
        lambda: ({'task-1': {'status': 'next'}}, {'ignored': True}),
    )

    rows, meta = tasks.load_work_item_state('control_plane')
    assert rows == {'task-1': {'status': 'next'}}
    assert meta['provider'] == 'control_plane'
    assert meta['state_source'] == 'control_plane-events'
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


def test_gitlab_client_load_task_state_parses_description_sections(monkeypatch):
    client = tasks._GitLabTaskClient(  # noqa: SLF001
        base_url='https://gitlab.example.com',
        token='token',
        project_id='123',
        timeout_seconds=5,
    )
    payload = SimpleNamespace(
        goal='Close the quality gate drift.',
        acceptance=['Reproduce issue', 'Validate fix'],
        scope='skills-evolution',
        owner='skill-evolution-bot',
        risk_budget='low',
        commit_type='docs',
        priority=3,
        files='skills/demo/SKILL.md,skills/demo/agents/interface.yaml',
        recommended_lane='kernel',
        kernel_compaction_frontload=True,
        compaction_required=True,
        transition_reuse_decisions=['extract'],
        subject_ids=['repo.kernel'],
        transition_ids=['transition.commit.repo.kernel'],
    )
    description = tasks._build_gitlab_description(  # noqa: SLF001
        payload=payload,
        task_id='task-42',
        status='next',
    )
    monkeypatch.setattr(
        client,
        '_list_managed_issues',
        lambda include_closed=True: [  # noqa: ARG005
            {
                'iid': 42,
                'title': 'Task 42',
                'state': 'opened',
                'labels': [
                    'di-effect-work-item',
                    'provider::gitlab',
                    'status::next',
                    'scope::skills-evolution',
                    'priority::3',
                    'task-id::task-42',
                ],
                'description': description,
            }
        ],
    )

    rows, meta = client.load_task_state()  # noqa: SLF001

    assert meta['issues_scanned'] == 1
    assert rows['task-42']['goal'] == 'Close the quality gate drift.'
    assert rows['task-42']['acceptance'] == ['Reproduce issue', 'Validate fix']
    assert rows['task-42']['risk_budget'] == 'low'
    assert rows['task-42']['commit_type'] == 'docs'
    assert rows['task-42']['responsible_agent_id'] == 'skill-evolution-bot'
    assert rows['task-42']['recommended_lane'] == 'kernel'
    assert rows['task-42']['kernel_compaction_frontload'] is True
    assert rows['task-42']['compaction_required'] is True
    assert rows['task-42']['transition_reuse_decisions'] == ['extract']
    assert rows['task-42']['subject_ids'] == ['repo.kernel']
    assert rows['task-42']['transition_ids'] == ['transition.commit.repo.kernel']
    assert rows['task-42']['files'] == [
        'skills/demo/SKILL.md',
        'skills/demo/agents/interface.yaml',
    ]


def test_youtrack_client_load_task_state_parses_description_sections(monkeypatch):
    client = tasks._YouTrackTaskClient(  # noqa: SLF001
        base_url='https://youtrack.example.com',
        token='token',
        project='DIE',
        timeout_seconds=5,
    )
    payload = SimpleNamespace(
        goal='Refresh external provider skill tasks.',
        acceptance=['Inspect drift', 'Sync state'],
        scope='skills-evolution',
        owner='skill-evolution-bot',
        risk_budget='low',
        commit_type='docs',
        priority=4,
        files='skills/demo/SKILL.md,skills/demo/agents/interface.yaml',
        recommended_lane='kernel',
        kernel_compaction_frontload=True,
        compaction_required=True,
        transition_reuse_decisions=['extract'],
        subject_ids=['repo.kernel'],
        transition_ids=['transition.commit.repo.kernel'],
    )
    description = tasks._build_youtrack_description(  # noqa: SLF001
        payload=payload,
        task_id='task-77',
        status='next',
    )
    monkeypatch.setattr(
        client,
        '_list_managed_issues',
        lambda include_closed=True: [  # noqa: ARG005
            {
                'id': '2-77',
                'idReadable': 'DIE-77',
                'summary': 'Task 77',
                'resolved': None,
                'tags': [
                    {'name': 'di-effect-work-item'},
                    {'name': 'status-next'},
                    {'name': 'scope-skills-evolution'},
                    {'name': 'priority-4'},
                    {'name': 'task-id-task-77'},
                ],
                'description': description,
            }
        ],
    )

    rows, meta = client.load_task_state()  # noqa: SLF001

    assert meta['issues_scanned'] == 1
    assert rows['task-77']['goal'] == 'Refresh external provider skill tasks.'
    assert rows['task-77']['acceptance'] == ['Inspect drift', 'Sync state']
    assert rows['task-77']['risk_budget'] == 'low'
    assert rows['task-77']['commit_type'] == 'docs'
    assert rows['task-77']['responsible_agent_id'] == 'skill-evolution-bot'
    assert rows['task-77']['recommended_lane'] == 'kernel'
    assert rows['task-77']['kernel_compaction_frontload'] is True
    assert rows['task-77']['compaction_required'] is True
    assert rows['task-77']['transition_reuse_decisions'] == ['extract']
    assert rows['task-77']['subject_ids'] == ['repo.kernel']
    assert rows['task-77']['transition_ids'] == ['transition.commit.repo.kernel']
    assert rows['task-77']['files'] == [
        'skills/demo/SKILL.md',
        'skills/demo/agents/interface.yaml',
    ]


def test_load_work_item_state_for_gitlab_captures_adapter_error(monkeypatch):
    def _boom():
        raise ConfigError('missing env', key='provider')

    monkeypatch.setattr(tasks, '_make_gitlab_client', _boom)
    rows, meta = tasks.load_work_item_state('gitlab')
    assert rows == {}
    assert 'state_error' in meta
    assert meta['state_error_provider'] == 'gitlab'
    assert meta['state_error_category'] == 'missing_env'


def test_load_work_item_state_for_youtrack_captures_adapter_error(monkeypatch):
    def _boom():
        raise ConfigError('missing env', key='provider')

    monkeypatch.setattr(tasks, '_make_youtrack_client', _boom)
    rows, meta = tasks.load_work_item_state('youtrack')
    assert rows == {}
    assert 'state_error' in meta
    assert meta['state_error_provider'] == 'youtrack'
    assert meta['state_error_category'] == 'missing_env'


def test_state_error_metadata_classifies_permission_http_status():
    meta = tasks._state_error_metadata(  # noqa: SLF001
        RuntimeError(
            'GitLab task adapter request failed: method=GET path=issues '
            'status=403 detail={"message":"403 Forbidden"}'
        ),
        provider='gitlab',
    )
    assert meta['state_error_provider'] == 'gitlab'
    assert meta['state_error_status'] == 403
    assert meta['state_error_category'] == 'permission'


def test_create_work_item_dispatches_to_control_plane(monkeypatch):
    called = {'task_id': ''}

    def _fake_add(payload: SimpleNamespace) -> int:
        called['task_id'] = str(payload.task_id)
        return 0

    monkeypatch.setattr(tasks, '_run_task_add_impl', _fake_add)
    payload = SimpleNamespace(task_id='task-42')
    result = tasks.create_work_item(payload, provider='control_plane')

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


def test_update_and_transition_dispatch_to_control_plane(monkeypatch):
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
    assert tasks.update_work_item(payload, provider='control_plane') == 0
    assert tasks.transition_work_item(payload, provider='control_plane') == 0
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


def test_youtrack_list_managed_issues_falls_back_when_tag_query_invalid(monkeypatch):
    client = tasks._YouTrackTaskClient(  # noqa: SLF001
        base_url='https://youtrack.example.com',
        token='token',
        project='DIE',
        timeout_seconds=5,
    )
    seen_queries = []

    def _fake_request(*, method, path, query=None, body=None):
        del method, path, body
        seen_queries.append(str((query or {}).get('query') or ''))
        if len(seen_queries) == 1:
            raise RuntimeError(
                'YouTrack task adapter request failed: method=GET path=issues '
                'status=400 detail={"error":"invalid_query","error_field":"query"}'
            )
        return [
            {
                'id': '2-1',
                'idReadable': 'DIE-1',
                'summary': 'managed by marker',
                'description': '<!-- di-effect-work-item:task-1 -->',
                'resolved': None,
                'tags': [],
            },
            {
                'id': '2-2',
                'idReadable': 'DIE-2',
                'summary': 'not managed',
                'description': 'plain issue',
                'resolved': None,
                'tags': [],
            },
        ]

    monkeypatch.setattr(client, '_request', _fake_request)
    rows = client._list_managed_issues(include_closed=True)  # noqa: SLF001

    assert len(rows) == 1
    assert rows[0]['idReadable'] == 'DIE-1'
    assert len(seen_queries) == 2
    assert 'tag: di-effect-work-item' in seen_queries[0]
    assert 'tag: di-effect-work-item' not in seen_queries[1]


def test_is_managed_youtrack_issue_supports_managed_tag_without_task_id():
    issue = {
        'description': 'legacy managed issue without marker',
        'tags': [{'name': 'di-effect-work-item'}],
    }
    assert tasks._is_managed_youtrack_issue(issue) is True  # noqa: SLF001


def test_youtrack_list_managed_issues_falls_back_when_tag_query_filters_to_zero(monkeypatch):
    client = tasks._YouTrackTaskClient(  # noqa: SLF001
        base_url='https://youtrack.example.com',
        token='token',
        project='DIE',
        timeout_seconds=5,
    )
    seen_queries = []

    def _fake_request(*, method, path, query=None, body=None):
        del method, path, body
        seen_queries.append(str((query or {}).get('query') or ''))
        if len(seen_queries) == 1:
            return [
                {
                    'id': '2-2',
                    'idReadable': 'DIE-2',
                    'summary': 'tagged but not managed',
                    'description': 'plain issue',
                    'resolved': None,
                    'tags': [{'name': 'random'}],
                }
            ]
        return [
            {
                'id': '2-1',
                'idReadable': 'DIE-1',
                'summary': 'managed by marker',
                'description': '<!-- di-effect-work-item:task-1 -->',
                'resolved': None,
                'tags': [],
            }
        ]

    monkeypatch.setattr(client, '_request', _fake_request)
    rows = client._list_managed_issues(include_closed=True)  # noqa: SLF001

    assert len(rows) == 1
    assert rows[0]['idReadable'] == 'DIE-1'
    assert len(seen_queries) == 2
    assert 'tag: di-effect-work-item' in seen_queries[0]
    assert 'tag: di-effect-work-item' not in seen_queries[1]


def test_status_from_youtrack_issue_uses_description_metadata():
    issue = {
        'description': '\n'.join(['## Metadata', '- status: `in-review`']),
        'resolved': None,
    }
    status = tasks._status_from_youtrack_issue(issue=issue, tags=[])  # noqa: SLF001
    assert status == 'in-review'


def test_youtrack_create_work_item_payload_omits_tags(monkeypatch):
    client = tasks._YouTrackTaskClient(  # noqa: SLF001
        base_url='https://youtrack.example.com',
        token='token',
        project='DIE',
        timeout_seconds=5,
    )
    captured = {}
    monkeypatch.setattr(client, '_find_issue_by_task_id', lambda **_kwargs: None)

    def _fake_request(*, method, path, query=None, body=None):
        captured['method'] = method
        captured['path'] = path
        captured['query'] = dict(query or {})
        captured['body'] = dict(body or {})
        return {'id': '2-1', 'idReadable': 'DIE-1'}

    monkeypatch.setattr(client, '_request', _fake_request)
    payload = SimpleNamespace(task_id='task-1', title='Task 1', status='next')

    assert client.create_work_item(payload) == 0
    assert captured['method'] == 'POST'
    assert captured['path'] == 'issues'
    assert 'tags' not in captured['body']


def test_youtrack_transition_work_item_payload_omits_tags(monkeypatch):
    client = tasks._YouTrackTaskClient(  # noqa: SLF001
        base_url='https://youtrack.example.com',
        token='token',
        project='DIE',
        timeout_seconds=5,
    )
    captured = {}
    monkeypatch.setattr(
        client,
        '_find_issue_by_task_id',
        lambda **_kwargs: {'id': '2-1', 'description': '<!-- di-effect-work-item:task-1 -->'},
    )

    def _fake_request(*, method, path, query=None, body=None):
        captured['method'] = method
        captured['path'] = path
        captured['query'] = dict(query or {})
        captured['body'] = dict(body or {})
        return {'id': '2-1', 'idReadable': 'DIE-1'}

    monkeypatch.setattr(client, '_request', _fake_request)
    payload = SimpleNamespace(task_id='task-1', status='next')

    assert client.transition_work_item(payload) == 0
    assert captured['method'] == 'POST'
    assert 'tags' not in captured['body']
