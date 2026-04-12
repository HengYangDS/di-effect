"""Tests for scripts.run.run_work_tracking_dual_track_reconcile."""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from types import SimpleNamespace

from scripts.run import run_work_tracking_dual_track_reconcile as module
from tests._json import load_json_mapping_file

# ============================================================================
# Helpers
# ============================================================================


def _args(**overrides):
    payload = {
        'source_provider': 'gitlab',
        'target_provider': 'youtrack',
        'max_diffs': 20,
        'exit_on_drift': False,
        'output_json': 'var/artifacts/work_tracking/dual-track.json',
        'env_file': '.config/env/tools/.env.tools.local',
        'no_env_file': True,
        'use_mcp_auth_token_fallback': True,
    }
    payload.update(overrides)
    return SimpleNamespace(**payload)


# ============================================================================
# Tests
# ============================================================================


def test_compare_states_reports_no_drift_for_identical_rows():
    comparison = module._compare_states(  # noqa: SLF001
        source_state={
            'TASK-1': {'status': 'next', 'priority': 2, 'scope': 'agentic', 'title': 'A'},
        },
        target_state={
            'TASK-1': {'status': 'next', 'priority': 2, 'scope': 'agentic', 'title': 'A'},
        },
        max_diffs=10,
    )
    assert comparison['drift_count'] == 0
    assert comparison['mismatches'] == []
    assert comparison['missing_in_target'] == []
    assert comparison['extra_in_target'] == []
    assert comparison['truncated'] is False


def test_compare_states_reports_missing_and_mismatch_with_truncation():
    comparison = module._compare_states(  # noqa: SLF001
        source_state={
            'TASK-1': {'status': 'next', 'priority': 1, 'scope': 'agentic', 'title': 'A'},
            'TASK-2': {'status': 'doing', 'priority': 2, 'scope': 'agentic', 'title': 'B'},
            'TASK-3': {'status': 'done', 'priority': 3, 'scope': 'core', 'title': 'C'},
        },
        target_state={
            'TASK-1': {'status': 'doing', 'priority': 1, 'scope': 'agentic', 'title': 'A'},
            'TASK-2': {'status': 'doing', 'priority': 4, 'scope': 'agentic', 'title': 'B!'},
            'TASK-X': {'status': 'next', 'priority': 1, 'scope': 'misc', 'title': 'X'},
        },
        max_diffs=1,
    )
    assert comparison['missing_in_target'] == ['TASK-3']
    assert comparison['extra_in_target'] == ['TASK-X']
    assert comparison['field_mismatch_total'] == 2
    assert len(comparison['mismatches']) == 1
    assert comparison['truncated'] is True
    assert comparison['drift_count'] == 4


def test_run_writes_output_and_returns_zero_when_allow_drift(tmp_path, monkeypatch):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'resolve_work_provider_name', lambda value: str(value).lower())

    def _fake_load(provider):  # noqa: ANN001
        if provider == 'gitlab':
            return (
                {'TASK-1': {'status': 'next', 'priority': 1, 'scope': 'agentic', 'title': 'A'}},
                {'provider': 'gitlab'},
            )
        return (
            {'TASK-1': {'status': 'doing', 'priority': 1, 'scope': 'agentic', 'title': 'A'}},
            {'provider': 'youtrack'},
        )

    monkeypatch.setattr(module, 'load_work_item_state', _fake_load)
    args = _args()
    exit_code = module._run(args)  # noqa: SLF001
    output = tmp_path / Path(args.output_json)

    assert exit_code == 0
    assert output.is_file()
    payload = load_json_mapping_file(output)
    assert payload['summary']['status'] == 'drift'
    assert payload['summary']['drift_count'] == 1


def test_run_returns_one_when_exit_on_drift_enabled(tmp_path, monkeypatch):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'resolve_work_provider_name', lambda value: str(value).lower())
    monkeypatch.setattr(
        module,
        'load_work_item_state',
        lambda provider: (
            {'TASK-1': {'status': 'next', 'priority': 1, 'scope': 'agentic', 'title': 'A'}}
            if provider == 'gitlab'
            else {'TASK-1': {'status': 'doing', 'priority': 1, 'scope': 'agentic', 'title': 'A'}},
            {'provider': provider},
        ),
    )
    args = _args(exit_on_drift=True)
    assert module._run(args) == 1  # noqa: SLF001


def test_run_returns_one_when_provider_state_has_error(tmp_path, monkeypatch):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'resolve_work_provider_name', lambda value: str(value).lower())

    def _fake_load(provider):  # noqa: ANN001
        if provider == 'gitlab':
            return ({}, {'provider': 'gitlab', 'state_error': 'gitlab unavailable'})
        return ({}, {'provider': 'youtrack'})

    monkeypatch.setattr(module, 'load_work_item_state', _fake_load)
    args = _args()
    exit_code = module._run(args)  # noqa: SLF001
    output = tmp_path / Path(args.output_json)
    payload = load_json_mapping_file(output)

    assert exit_code == 1
    assert payload['summary']['status'] == 'error'
    assert payload['summary']['errors']


def test_run_uses_shared_env_overlay_helper(tmp_path, monkeypatch):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'resolve_work_provider_name', lambda value: str(value).lower())
    captured = {'helper': {}, 'seen_tokens': []}

    def _fake_overlay(  # noqa: ANN001
        *, root, env_file, no_env_file, use_mcp_auth_token_fallback, source_env=None
    ):
        _ = source_env
        captured['helper'] = {
            'root': root,
            'env_file': env_file,
            'no_env_file': no_env_file,
            'use_mcp_auth_token_fallback': use_mcp_auth_token_fallback,
        }
        return (
            {'DI_EFFECT_GITLAB_TOKEN': 'token-from-overlay'},
            {'token_fallback_applied': False, 'url_fallback_applied': False},
        )

    def _fake_load(provider):  # noqa: ANN001
        captured['seen_tokens'].append(os.environ.get('DI_EFFECT_GITLAB_TOKEN'))
        return ({}, {'provider': provider})

    monkeypatch.setattr(module, 'load_work_tracking_env_overlay', _fake_overlay)
    monkeypatch.setattr(module, 'load_work_item_state', _fake_load)

    args = _args(
        env_file='.config/env/tools/.env.test',
        no_env_file=False,
        use_mcp_auth_token_fallback=False,
    )
    exit_code = module._run(args)  # noqa: SLF001

    assert exit_code == 0
    assert captured['helper'] == {
        'root': tmp_path,
        'env_file': '.config/env/tools/.env.test',
        'no_env_file': False,
        'use_mcp_auth_token_fallback': False,
    }
    assert captured['seen_tokens'] == ['token-from-overlay', 'token-from-overlay']
