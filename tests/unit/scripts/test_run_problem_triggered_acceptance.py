"""Tests for scripts.run.run_problem_triggered_acceptance."""

# ============================================================================
# Imports
# ============================================================================

import json
from types import SimpleNamespace

import pytest

from di_effect_tooling.cli.runtime import typer
from scripts.run import run_problem_triggered_acceptance as module

# ============================================================================
# Helpers
# ============================================================================


def _args(**overrides):
    payload = {
        'trigger': module.TRIGGER_CODE_CHANGE,
        'source_provider': 'youtrack',
        'target_provider': 'gitlab',
        'continue_on_failure': True,
        'env_file': '.config/env/tools/.env.tools.local',
        'no_env_file': True,
        'use_mcp_auth_token_fallback': True,
        'run_id': 'pta-001',
        'output_json': 'var/artifacts/autonomy/problem_triggered_acceptance/latest.json',
        'archive_dir': 'var/artifacts/autonomy/problem_triggered_acceptance/archive',
        'index_file': 'var/artifacts/autonomy/problem_triggered_acceptance/index.ndjson',
    }
    payload.update(overrides)
    return SimpleNamespace(**payload)


# ============================================================================
# Tests
# ============================================================================


def test_run_rejects_unknown_trigger():
    with pytest.raises(typer.BadParameter, match='trigger must be one of'):
        module._run(_args(trigger='unknown'))  # noqa: SLF001


def test_build_steps_control_plane_contains_expected_steps():
    rows = module._build_steps(  # noqa: SLF001
        args=_args(trigger=module.TRIGGER_CONTROL_PLANE_RISK),
        trigger=module.TRIGGER_CONTROL_PLANE_RISK,
        step_root=module.Path(
            'var/artifacts/autonomy/problem_triggered_acceptance/archive/pta-001'
        ),
    )
    names = [str(row['name']) for row in rows]
    assert names == ['cutover_dry_run_plan', 'master_switch_drill', 'dual_track_reconcile']
    assert '--mirror-dry-run' in rows[0]['command']
    assert '--run-cutover-dry-run' in rows[1]['command']
    assert '--allow-drift' in rows[2]['command']


def test_run_fail_fast_stops_after_first_failure(tmp_path, monkeypatch):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_utc_stamp', lambda: '20260320T180000Z')
    calls = []

    def _fake_run_command(command, *, cwd, capture_output, check):  # noqa: ANN001
        _ = (cwd, capture_output, check)
        calls.append(list(command))
        if len(calls) == 1:
            return SimpleNamespace(returncode=1, stdout='', stderr='boom')
        return SimpleNamespace(returncode=0, stdout='ok', stderr='')

    monkeypatch.setattr(module, 'run_command', _fake_run_command)
    exit_code = module._run(_args(continue_on_failure=False))  # noqa: SLF001
    report = json.loads(
        (tmp_path / 'var/artifacts/autonomy/problem_triggered_acceptance/latest.json').read_text(
            encoding='utf-8'
        )
    )

    assert exit_code == 1
    assert len(calls) == 1
    assert report['summary']['status'] == 'blocked'
    assert report['summary']['failed_steps'] == ['doc_checks_fast']


def test_run_success_writes_report_and_index(tmp_path, monkeypatch):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_utc_stamp', lambda: '20260320T180001Z')

    def _fake_run_command(command, *, cwd, capture_output, check):  # noqa: ANN001
        _ = (command, cwd, capture_output, check)
        return SimpleNamespace(returncode=0, stdout='ok', stderr='')

    monkeypatch.setattr(module, 'run_command', _fake_run_command)
    exit_code = module._run(_args())  # noqa: SLF001

    latest = tmp_path / 'var/artifacts/autonomy/problem_triggered_acceptance/latest.json'
    archive = (
        tmp_path
        / 'var/artifacts/autonomy/problem_triggered_acceptance/archive/problem_triggered_acceptance.pta-001.json'
    )
    index = tmp_path / 'var/artifacts/autonomy/problem_triggered_acceptance/index.ndjson'
    payload = json.loads(latest.read_text(encoding='utf-8'))
    entry = json.loads(index.read_text(encoding='utf-8').strip())

    assert exit_code == 0
    assert latest.is_file()
    assert archive.is_file()
    assert payload['summary']['status'] == 'pass'
    assert payload['summary']['step_count'] == 2
    assert entry['status'] == 'pass'
    assert entry['run_id'] == 'pta-001'
