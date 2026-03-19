"""Tests for scripts.run.run_work_tracking_state_mirror."""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from types import SimpleNamespace

from scripts.run import run_work_tracking_state_mirror

# ============================================================================
# Tests
# ============================================================================


def test_build_plan_create_update_transition_and_close():
    source_state = {
        'task-create': {
            'task_id': 'task-create',
            'title': 'Create',
            'scope': 'scope-a',
            'priority': 2,
            'status': 'next',
        },
        'task-update': {
            'task_id': 'task-update',
            'title': 'Updated title',
            'scope': 'scope-b',
            'priority': 3,
            'status': 'now',
        },
    }
    target_state = {
        'task-update': {
            'task_id': 'task-update',
            'title': 'Old title',
            'scope': 'scope-b',
            'priority': 1,
            'status': 'blocked',
        },
        'task-stale': {
            'task_id': 'task-stale',
            'title': 'Stale',
            'scope': 'scope-c',
            'priority': 2,
            'status': 'next',
        },
    }
    plan = run_work_tracking_state_mirror._build_plan(  # noqa: SLF001
        source_provider='youtrack',
        target_provider='gitlab',
        source_state=source_state,
        target_state=target_state,
        prune_stale=True,
    )
    actions = [str(item.get('action')) for item in plan]
    assert actions.count('create') == 1
    assert actions.count('update') == 1
    assert actions.count('transition') == 1
    assert actions.count('close-stale') == 1


def test_apply_plan_preview_marks_actions_planned():
    plan = [
        {
            'action': 'create',
            'task_id': 'task-a',
            'payload': {
                'task_id': 'task-a',
                'title': 'Title',
                'scope': 'scope',
                'priority': 2,
                'status': 'next',
            },
        }
    ]
    actions = run_work_tracking_state_mirror._apply_plan(  # noqa: SLF001
        plan=plan,
        apply=False,
        target_provider='gitlab',
        owner='bot',
    )
    assert len(actions) == 1
    assert actions[0]['status'] == 'planned'


def test_build_task_payload_close_stale_forces_done():
    payload = run_work_tracking_state_mirror._build_task_payload(  # noqa: SLF001
        task_id='task-z',
        row={
            'task_id': 'task-z',
            'title': 'Title',
            'scope': 'scope',
            'priority': 4,
            'status': 'next',
        },
        owner='bot',
        action='close-stale',
    )
    assert payload.task_id == 'task-z'
    assert payload.status == 'done'
    assert payload.priority == 4


def test_extract_bearer_token():
    token = run_work_tracking_state_mirror._extract_bearer_token('Bearer abc123')  # noqa: SLF001
    assert token == 'abc123'


def test_derive_youtrack_base_url_from_mcp_url():
    base_url = run_work_tracking_state_mirror._derive_youtrack_base_url_from_mcp_url(  # noqa: SLF001
        'http://127.0.0.1:8089/api/mcp'
    )
    assert base_url == 'http://127.0.0.1:8089'


def test_run_apply_uses_env_overlay_for_operations(tmp_path, monkeypatch):
    monkeypatch.setattr(run_work_tracking_state_mirror, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(run_work_tracking_state_mirror, 'resolve_work_provider_name', str)
    monkeypatch.setattr(
        run_work_tracking_state_mirror,
        '_resolve_env_overlay',
        lambda **_kwargs: {'DI_EFFECT_GITLAB_TOKEN': 'token-from-overlay'},
    )

    def _fake_load_state(provider):  # noqa: ANN001
        assert os.environ.get('DI_EFFECT_GITLAB_TOKEN') == 'token-from-overlay'
        if provider == 'youtrack':
            return (
                {
                    'task-1': {
                        'task_id': 'task-1',
                        'title': 'Task One',
                        'scope': 'scope',
                        'priority': 2,
                        'status': 'next',
                    }
                },
                {'provider': provider},
            )
        return ({}, {'provider': provider})

    captured = {'overlay_present': False}

    def _fake_apply_plan(*, plan, apply, target_provider, owner):  # noqa: ANN001
        captured['overlay_present'] = (
            os.environ.get('DI_EFFECT_GITLAB_TOKEN') == 'token-from-overlay'
        )
        _ = (apply, target_provider, owner)
        assert len(plan) == 1
        return [{'action': 'create', 'task_id': 'task-1', 'status': 'ok', 'message': ''}]

    monkeypatch.setattr(run_work_tracking_state_mirror, 'load_work_item_state', _fake_load_state)
    monkeypatch.setattr(run_work_tracking_state_mirror, '_apply_plan', _fake_apply_plan)
    args = SimpleNamespace(
        source_provider='youtrack',
        target_provider='gitlab',
        apply=True,
        prune_stale=False,
        env_file='.config/env/tools/.env.tools.local',
        no_env_file=False,
        report_json='var/artifacts/work_tracking/state_mirror.test.json',
        use_mcp_auth_token_fallback=True,
        owner='mirror-bot',
    )
    exit_code = run_work_tracking_state_mirror._run(args)  # noqa: SLF001

    assert exit_code == 0
    assert captured['overlay_present'] is True
    report = tmp_path / Path(args.report_json)
    assert report.is_file()


def test_run_fails_when_source_or_target_state_loading_has_errors(tmp_path, monkeypatch):
    monkeypatch.setattr(run_work_tracking_state_mirror, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(run_work_tracking_state_mirror, 'resolve_work_provider_name', str)
    monkeypatch.setattr(
        run_work_tracking_state_mirror, '_resolve_env_overlay', lambda **_kwargs: {}
    )

    def _fake_load_state(provider):  # noqa: ANN001
        if provider == 'youtrack':
            return ({}, {'state_error': 'YouTrack env missing'})
        return ({}, {'state_error': 'GitLab env missing'})

    monkeypatch.setattr(run_work_tracking_state_mirror, 'load_work_item_state', _fake_load_state)
    args = SimpleNamespace(
        source_provider='youtrack',
        target_provider='gitlab',
        apply=False,
        prune_stale=False,
        env_file='.config/env/tools/.env.tools.local',
        no_env_file=True,
        report_json='var/artifacts/work_tracking/state_mirror.error.json',
        use_mcp_auth_token_fallback=True,
        owner='mirror-bot',
    )
    exit_code = run_work_tracking_state_mirror._run(args)  # noqa: SLF001

    assert exit_code == 1
    report = tmp_path / Path(args.report_json)
    payload = report.read_text(encoding='utf-8')
    assert 'source provider state load failed' in payload
    assert 'target provider state load failed' in payload
