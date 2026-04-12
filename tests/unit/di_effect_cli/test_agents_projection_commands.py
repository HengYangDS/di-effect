"""Tests for explicit authority-projection agent commands."""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from types import SimpleNamespace

import di_effect_cli.agents.commands.projection as projection_cmd
from tests._json import load_json_mapping_file

# ============================================================================
# Tests
# ============================================================================


def test_run_project_plan_uses_overlay_and_writes_report(tmp_path, monkeypatch):
    monkeypatch.setattr(projection_cmd, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        projection_cmd,
        'resolve_control_plane_lock_status',
        lambda *_args, **_kwargs: {
            'provider': 'youtrack',
            'single_master_provider': 'youtrack',
            'ready': True,
            'control_plane_locked': True,
            'missing_env': [],
        },
    )
    monkeypatch.setattr(
        projection_cmd,
        'load_work_tracking_env_overlay',
        lambda **_kwargs: (
            {'DI_EFFECT_YOUTRACK_TOKEN': 'token-from-overlay'},
            {'token_fallback_applied': False, 'url_fallback_applied': False},
        ),
    )

    def _fake_load_state(provider):  # noqa: ANN001
        assert os.environ.get('DI_EFFECT_YOUTRACK_TOKEN') == 'token-from-overlay'
        if provider == 'control_plane':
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

    monkeypatch.setattr(projection_cmd, 'load_work_item_state', _fake_load_state)

    args = SimpleNamespace(
        apply=False,
        prune_stale=False,
        env_file='.config/env/tools/.env.tools.local',
        no_env_file=False,
        report_json='state_mirror.project_plan.json',
        use_mcp_auth_token_fallback=True,
        owner='',
        json=False,
        json_lines=False,
    )
    exit_code = projection_cmd.run_project(args)

    assert exit_code == 0
    report = tmp_path / Path(args.report_json)
    assert report.is_file()
    payload = load_json_mapping_file(report)
    assert payload['source_provider'] == 'control_plane'
    assert payload['target_provider'] == 'youtrack'
    assert payload['metrics']['planned_actions'] == 1
    assert payload['actions'][0]['status'] == 'planned'


def test_run_project_emits_json_and_fails_on_state_errors(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(projection_cmd, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        projection_cmd,
        'resolve_control_plane_lock_status',
        lambda *_args, **_kwargs: {
            'provider': 'youtrack',
            'single_master_provider': 'youtrack',
            'ready': False,
            'control_plane_locked': True,
            'missing_env': ['DI_EFFECT_YOUTRACK_TOKEN'],
        },
    )
    monkeypatch.setattr(
        projection_cmd,
        'load_work_tracking_env_overlay',
        lambda **_kwargs: ({}, {'token_fallback_applied': False, 'url_fallback_applied': False}),
    )

    def _fake_load_state(provider):  # noqa: ANN001
        if provider == 'control_plane':
            return ({}, {'provider': provider})
        return ({}, {'state_error': 'YouTrack env missing'})

    monkeypatch.setattr(projection_cmd, 'load_work_item_state', _fake_load_state)

    args = SimpleNamespace(
        apply=False,
        prune_stale=False,
        env_file='',
        no_env_file=True,
        report_json='var/artifacts/work_tracking/state_mirror.project_error.json',
        use_mcp_auth_token_fallback=True,
        owner='',
        json=True,
        json_lines=False,
    )
    exit_code = projection_cmd.run_project(args)

    assert exit_code == 1
    stdout = capsys.readouterr().out
    assert 'source provider state load failed' not in stdout
    assert 'target provider state load failed' in stdout
    report = tmp_path / Path(args.report_json)
    payload = load_json_mapping_file(report)
    assert payload['metrics']['failed_actions'] == 1
    assert payload['state_errors'] == ['target provider state load failed: YouTrack env missing']


def test_run_project_rejects_when_authority_is_local_control_plane(monkeypatch):
    monkeypatch.setattr(
        projection_cmd,
        'resolve_control_plane_lock_status',
        lambda *_args, **_kwargs: {
            'provider': 'control_plane',
            'single_master_provider': 'control_plane',
        },
    )

    args = SimpleNamespace(
        apply=False,
        prune_stale=False,
        env_file='',
        no_env_file=False,
        report_json='',
        use_mcp_auth_token_fallback=True,
        owner='',
        json=False,
        json_lines=False,
    )

    assert projection_cmd.run_project(args) == 1
