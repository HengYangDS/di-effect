"""Tests for ``di_effect_tooling.work_tracking.tasks`` private APIs."""

# ============================================================================
# Imports
# ============================================================================

from types import SimpleNamespace

import pytest

import di_effect_tooling.work_tracking.tasks as mod
from di_effect_core.exceptions.config import ConfigError

# ============================================================================
# _payload_task_id
# ============================================================================


def test_payload_task_id_returns_stripped_value():
    assert mod._payload_task_id(SimpleNamespace(task_id='  t-1 ')) == 't-1'  # noqa: SLF001


def test_payload_task_id_raises_on_missing():
    with pytest.raises(ConfigError):
        mod._payload_task_id(SimpleNamespace())  # noqa: SLF001


def test_payload_task_id_raises_on_empty():
    with pytest.raises(ConfigError):
        mod._payload_task_id(SimpleNamespace(task_id='  '))  # noqa: SLF001


# ============================================================================
# _payload_status
# ============================================================================


def test_payload_status_returns_normalized():
    assert mod._payload_status(SimpleNamespace(status='DONE')) == 'done'  # noqa: SLF001


def test_payload_status_defaults_to_next():
    assert mod._payload_status(SimpleNamespace()) == 'next'  # noqa: SLF001


# ============================================================================
# _normalize_labels
# ============================================================================


def test_normalize_labels_from_list():
    assert mod._normalize_labels(['a', ' b ', 'a']) == ['a', 'b']  # noqa: SLF001


def test_normalize_labels_from_string():
    assert mod._normalize_labels('a, b, c') == ['a', 'b', 'c']  # noqa: SLF001


def test_normalize_labels_from_invalid():
    assert mod._normalize_labels(42) == []  # noqa: SLF001


# ============================================================================
# _normalize_youtrack_tags
# ============================================================================


def test_normalize_youtrack_tags():
    raw = [{'name': 'tag-a'}, {'name': ' tag-b '}, {'name': 'tag-a'}]
    assert mod._normalize_youtrack_tags(raw) == ['tag-a', 'tag-b']  # noqa: SLF001


def test_normalize_youtrack_tags_non_list():
    assert mod._normalize_youtrack_tags('not-a-list') == []  # noqa: SLF001


# ============================================================================
# _coerce_dict_items
# ============================================================================


def test_coerce_dict_items():
    raw = [{'a': 1}, 'skip', {'b': 2}]
    assert mod._coerce_dict_items(raw) == [{'a': 1}, {'b': 2}]  # noqa: SLF001


def test_coerce_dict_items_non_list():
    assert mod._coerce_dict_items('string') == []  # noqa: SLF001


# ============================================================================
# _label_value / _label_int_value
# ============================================================================


def test_label_value_found():
    assert mod._label_value(['status::done', 'other'], 'status::') == 'done'  # noqa: SLF001


def test_label_value_not_found():
    assert mod._label_value(['other'], 'status::') == ''  # noqa: SLF001


def test_label_int_value():
    assert mod._label_int_value(['priority::3', 'x'], 'priority::') == 3  # noqa: SLF001


def test_label_int_value_missing():
    assert mod._label_int_value([], 'priority::') == 0  # noqa: SLF001


# ============================================================================
# _youtrack_tag_value / _youtrack_tag_int_value
# ============================================================================


def test_youtrack_tag_value_found():
    assert mod._youtrack_tag_value(['status-done', 'x'], 'status-') == 'done'  # noqa: SLF001


def test_youtrack_tag_value_not_found():
    assert mod._youtrack_tag_value([], 'status-') == ''  # noqa: SLF001


def test_youtrack_tag_int_value():
    assert mod._youtrack_tag_int_value(['priority-5'], 'priority-') == 5  # noqa: SLF001


# ============================================================================
# _status_from_issue (GitLab)
# ============================================================================


def test_status_from_issue_uses_label():
    result = mod._status_from_issue(  # noqa: SLF001
        issue={'state': 'opened'},
        labels=['status::in-progress'],
    )
    assert result == 'in-progress'


def test_status_from_issue_uses_state_closed():
    result = mod._status_from_issue(issue={'state': 'closed'}, labels=[])  # noqa: SLF001
    assert result == 'done'


def test_status_from_issue_defaults_to_next():
    result = mod._status_from_issue(issue={'state': 'opened'}, labels=[])  # noqa: SLF001
    assert result == 'next'


# ============================================================================
# _status_from_youtrack_issue
# ============================================================================


def test_status_from_youtrack_issue_uses_tag():
    result = mod._status_from_youtrack_issue(  # noqa: SLF001
        issue={},
        tags=['status-active'],
    )
    assert result == 'active'


def test_status_from_youtrack_issue_uses_resolved():
    result = mod._status_from_youtrack_issue(  # noqa: SLF001
        issue={'resolved': 1234},
        tags=[],
    )
    assert result == 'done'


def test_status_from_youtrack_issue_uses_description_metadata():
    desc = '- status: `in-progress`'
    result = mod._status_from_youtrack_issue(  # noqa: SLF001
        issue={'description': desc},
        tags=[],
    )
    assert result == 'in-progress'


def test_status_from_youtrack_issue_defaults_to_next():
    result = mod._status_from_youtrack_issue(issue={}, tags=[])  # noqa: SLF001
    assert result == 'next'


# ============================================================================
# _youtrack_metadata_value
# ============================================================================


def test_youtrack_metadata_value_found():
    desc = '- status: `done`\n- task_id: `t1`'
    assert mod._youtrack_metadata_value(desc, 'status') == 'done'  # noqa: SLF001


def test_youtrack_metadata_value_not_found():
    assert mod._youtrack_metadata_value('no match', 'status') == ''  # noqa: SLF001


def test_youtrack_metadata_value_empty_key():
    assert mod._youtrack_metadata_value('anything', '') == ''  # noqa: SLF001


# ============================================================================
# _label_token
# ============================================================================


def test_label_token_normalizes():
    assert mod._label_token('Hello World!') == 'hello-world'  # noqa: SLF001


def test_label_token_empty():
    assert mod._label_token('') == 'unknown'  # noqa: SLF001


# ============================================================================
# _normalize_acceptance
# ============================================================================


def test_normalize_acceptance_from_list():
    assert mod._normalize_acceptance(['a', '', 'b']) == ['a', 'b']  # noqa: SLF001


def test_normalize_acceptance_from_string():
    assert mod._normalize_acceptance('single item') == ['single item']  # noqa: SLF001


def test_normalize_acceptance_from_empty_string():
    assert mod._normalize_acceptance('  ') == []  # noqa: SLF001


def test_normalize_acceptance_from_none():
    assert mod._normalize_acceptance(None) == []  # noqa: SLF001


# ============================================================================
# _extract_task_id / _extract_youtrack_task_id
# ============================================================================


def test_extract_task_id_from_description():
    issue = {'description': '<!-- di-effect-work-item:task-42 -->'}
    assert mod._extract_task_id(issue) == 'task-42'  # noqa: SLF001


def test_extract_task_id_from_label():
    issue = {'description': '', 'labels': ['task-id::my-task']}
    assert mod._extract_task_id(issue) == 'my-task'  # noqa: SLF001


def test_extract_task_id_empty():
    assert mod._extract_task_id({'description': '', 'labels': []}) == ''  # noqa: SLF001


def test_extract_youtrack_task_id_from_description():
    issue = {'description': '<!-- di-effect-work-item:yt-1 -->'}
    assert mod._extract_youtrack_task_id(issue) == 'yt-1'  # noqa: SLF001


def test_extract_youtrack_task_id_from_tag():
    issue = {'description': '', 'tags': [{'name': 'task-id-my-task'}]}
    assert mod._extract_youtrack_task_id(issue) == 'my-task'  # noqa: SLF001


# ============================================================================
# _safe_positive_int
# ============================================================================


def test_safe_positive_int_valid():
    assert mod._safe_positive_int('5', default=0) == 5  # noqa: SLF001


def test_safe_positive_int_zero():
    assert mod._safe_positive_int('0', default=99) == 99  # noqa: SLF001


def test_safe_positive_int_invalid():
    assert mod._safe_positive_int('abc', default=7) == 7  # noqa: SLF001


# ============================================================================
# _utc_now_ms
# ============================================================================


def test_utc_now_ms_returns_positive_int():
    result = mod._utc_now_ms()  # noqa: SLF001
    assert isinstance(result, int)
    assert result > 0


# ============================================================================
# _looks_like_placeholder
# ============================================================================


def test_looks_like_placeholder_true():
    assert mod._looks_like_placeholder('__SET_ME__') is True  # noqa: SLF001
    assert mod._looks_like_placeholder('YOUR_TOKEN_HERE') is True  # noqa: SLF001


def test_looks_like_placeholder_false():
    assert mod._looks_like_placeholder('real-token-value') is False  # noqa: SLF001


def test_looks_like_placeholder_empty():
    assert mod._looks_like_placeholder('') is True  # noqa: SLF001


# ============================================================================
# _required_env_value
# ============================================================================


def test_required_env_value_returns_value(monkeypatch):
    monkeypatch.setenv('TEST_VAR', 'real-value')
    assert mod._required_env_value('TEST_VAR', provider='test') == 'real-value'  # noqa: SLF001


def test_required_env_value_raises_on_missing(monkeypatch):
    monkeypatch.delenv('MISSING_VAR', raising=False)
    with pytest.raises(ConfigError):
        mod._required_env_value('MISSING_VAR', provider='test')  # noqa: SLF001


def test_required_env_value_raises_on_placeholder(monkeypatch):
    monkeypatch.setenv('PLACEHOLDER_VAR', '__SET_ME__')
    with pytest.raises(ConfigError):
        mod._required_env_value('PLACEHOLDER_VAR', provider='test')  # noqa: SLF001


# ============================================================================
# _extract_error_status
# ============================================================================


def test_extract_error_status_found():
    assert mod._extract_error_status('HTTP status=403 forbidden') == 403  # noqa: SLF001


def test_extract_error_status_not_found():
    assert mod._extract_error_status('no status code here') is None  # noqa: SLF001


# ============================================================================
# _classify_state_error
# ============================================================================


def test_classify_state_error_auth():
    assert mod._classify_state_error('x', status=401) == 'auth'  # noqa: SLF001


def test_classify_state_error_permission():
    assert mod._classify_state_error('x', status=403) == 'permission'  # noqa: SLF001


def test_classify_state_error_not_found():
    assert mod._classify_state_error('x', status=404) == 'not_found'  # noqa: SLF001


def test_classify_state_error_server():
    assert mod._classify_state_error('x', status=502) == 'provider_server'  # noqa: SLF001


def test_classify_state_error_schema():
    assert mod._classify_state_error('not valid json', status=None) == 'schema'  # noqa: SLF001


def test_classify_state_error_network_timeout():
    assert mod._classify_state_error('timed out', status=None) == 'network'  # noqa: SLF001


def test_classify_state_error_network_reason():
    assert mod._classify_state_error('reason=connection refused', status=None) == 'network'  # noqa: SLF001


def test_classify_state_error_missing_env():
    assert mod._classify_state_error('missing env var', status=None) == 'missing_env'  # noqa: SLF001


def test_classify_state_error_unknown():
    assert mod._classify_state_error('something else', status=None) == 'unknown'  # noqa: SLF001


# ============================================================================
# _build_youtrack_issue_query
# ============================================================================


def test_build_youtrack_issue_query_with_managed_tag():
    result = mod._build_youtrack_issue_query(  # noqa: SLF001
        project='PROJ',
        include_managed_tag=True,
        text='',
    )
    assert 'project: PROJ' in result
    assert 'tag: di-effect-work-item' in result


def test_build_youtrack_issue_query_without_managed_tag():
    result = mod._build_youtrack_issue_query(  # noqa: SLF001
        project='PROJ',
        include_managed_tag=False,
        text='search text',
    )
    assert 'tag:' not in result
    assert 'search text' in result


# ============================================================================
# _is_youtrack_invalid_query_error
# ============================================================================


def test_is_youtrack_invalid_query_error_true():
    exc = RuntimeError('HTTP status=400 invalid_query')
    assert mod._is_youtrack_invalid_query_error(exc) is True  # noqa: SLF001


def test_is_youtrack_invalid_query_error_false():
    exc = RuntimeError('some other error')
    assert mod._is_youtrack_invalid_query_error(exc) is False  # noqa: SLF001


# ============================================================================
# _resolve_callable
# ============================================================================


def test_resolve_callable_success():
    fn = mod._resolve_callable(  # noqa: SLF001
        module_path='os.path',
        callable_name='join',
    )
    assert callable(fn)


def test_resolve_callable_not_callable():
    with pytest.raises(TypeError, match='not callable'):
        mod._resolve_callable(  # noqa: SLF001
            module_path='os',
            callable_name='sep',
        )


# ============================================================================
# _require_supported_provider / _unsupported_provider_error
# ============================================================================


def test_require_supported_provider_ok():
    mod._require_supported_provider(  # noqa: SLF001
        'gitlab',
        capability='state',
        allowed=('gitlab', 'youtrack'),
    )


def test_require_supported_provider_raises():
    with pytest.raises(ConfigError):
        mod._require_supported_provider(  # noqa: SLF001
            'unknown',
            capability='state',
            allowed=('gitlab',),
        )


def test_unsupported_provider_error():
    exc = mod._unsupported_provider_error(  # noqa: SLF001
        'bad',
        capability='op',
        allowed=('gitlab',),
    )
    assert isinstance(exc, ConfigError)


# ============================================================================
# _build_gitlab_labels
# ============================================================================


def test_build_gitlab_labels_basic():
    payload = SimpleNamespace(
        scope='core',
        owner='bot-1',
        risk_budget='medium',
        commit_type='feat',
        priority=2,
    )
    labels = mod._build_gitlab_labels(  # noqa: SLF001
        payload=payload,
        task_id='task-1',
        status='now',
        existing_labels=['unrelated', 'di-effect-work-item'],
    )
    assert 'di-effect-work-item' in labels
    assert 'unrelated' in labels
    assert any('status::' in l for l in labels)
    assert any('scope::' in l for l in labels)
    assert any('owner::' in l for l in labels)
    assert any('risk::' in l for l in labels)
    assert any('type::' in l for l in labels)
    assert any('priority::' in l for l in labels)
    assert any('task-id::' in l for l in labels)


def test_build_gitlab_labels_strips_old_managed():
    payload = SimpleNamespace()
    labels = mod._build_gitlab_labels(  # noqa: SLF001
        payload=payload,
        task_id='t',
        status='next',
        existing_labels=['status::old', 'keep-me'],
    )
    assert 'keep-me' in labels
    assert not any(l == 'status::old' for l in labels)


# ============================================================================
# _build_youtrack_tags
# ============================================================================


def test_build_youtrack_tags_basic():
    payload = SimpleNamespace(
        scope='data',
        owner='agent-2',
        risk_budget='high',
        commit_type='fix',
        priority=1,
    )
    tags = mod._build_youtrack_tags(  # noqa: SLF001
        payload=payload,
        task_id='yt-1',
        status='done',
        existing_tags=['custom-tag', 'di-effect-work-item'],
    )
    assert 'di-effect-work-item' in tags
    assert 'custom-tag' in tags
    assert any('status-' in t for t in tags)
    assert any('scope-' in t for t in tags)
    assert any('task-id-' in t for t in tags)


# ============================================================================
# _build_work_item_description
# ============================================================================


def test_build_work_item_description_full():
    payload = SimpleNamespace(
        goal='Ship it',
        acceptance=['Tests pass', 'Lint clean'],
        files='a.py',
        scope='core',
        owner='bot',
        risk_budget='low',
        commit_type='feat',
        priority='2',
    )
    desc = mod._build_work_item_description(  # noqa: SLF001
        provider='gitlab',
        payload=payload,
        task_id='task-1',
        status='now',
    )
    assert '<!-- di-effect-work-item:task-1 -->' in desc
    assert '## Goal' in desc
    assert 'Ship it' in desc
    assert '- Tests pass' in desc
    assert '- Lint clean' in desc
    assert 'provider: gitlab' in desc
    assert 'scope: `core`' in desc
    assert 'owner: `bot`' in desc
    assert 'risk_budget: `low`' in desc
    assert 'commit_type: `feat`' in desc
    assert 'priority: `2`' in desc
    assert '## Files' in desc


def test_build_work_item_description_minimal():
    payload = SimpleNamespace()
    desc = mod._build_work_item_description(  # noqa: SLF001
        provider='youtrack',
        payload=payload,
        task_id='t',
        status='next',
    )
    assert 'No explicit goal provided' in desc
    assert 'No explicit acceptance criteria' in desc
    assert '## Files' not in desc


def test_build_gitlab_description_delegates():
    payload = SimpleNamespace(goal='G')
    desc = mod._build_gitlab_description(  # noqa: SLF001
        payload=payload,
        task_id='t1',
        status='now',
    )
    assert 'provider: gitlab' in desc


def test_build_youtrack_description_delegates():
    payload = SimpleNamespace(goal='G')
    desc = mod._build_youtrack_description(  # noqa: SLF001
        payload=payload,
        task_id='t1',
        status='now',
    )
    assert 'provider: youtrack' in desc


# ============================================================================
# _make_gitlab_client / _make_youtrack_client
# ============================================================================


def test_make_gitlab_client(monkeypatch):
    monkeypatch.setenv('DI_EFFECT_GITLAB_URL', 'https://gitlab.example.com')
    monkeypatch.setenv('DI_EFFECT_GITLAB_TOKEN', 'secret')
    monkeypatch.setenv('DI_EFFECT_GITLAB_PROJECT_ID', '42')
    client = mod._make_gitlab_client()  # noqa: SLF001
    assert client.base_url == 'https://gitlab.example.com'
    assert client.project_id == '42'


def test_make_youtrack_client(monkeypatch):
    monkeypatch.setenv('DI_EFFECT_YOUTRACK_URL', 'https://yt.example.com')
    monkeypatch.setenv('DI_EFFECT_YOUTRACK_TOKEN', 'secret')
    monkeypatch.setenv('DI_EFFECT_YOUTRACK_PROJECT', 'PROJ')
    client = mod._make_youtrack_client()  # noqa: SLF001
    assert client.base_url == 'https://yt.example.com'
    assert client.project == 'PROJ'


# ============================================================================
# _state_error_metadata
# ============================================================================


def test_state_error_metadata():
    exc = RuntimeError('HTTP status=403 forbidden')
    result = mod._state_error_metadata(exc, provider='gitlab')  # noqa: SLF001
    assert result['state_error_status'] == 403
    assert result['state_error_category'] == 'permission'
    assert result['state_error_provider'] == 'gitlab'
