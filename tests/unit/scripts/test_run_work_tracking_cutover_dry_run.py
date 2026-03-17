"""Tests for scripts.run.run_work_tracking_cutover_dry_run."""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path
from types import SimpleNamespace

from scripts.run import run_work_tracking_cutover_dry_run as module

# ============================================================================
# Tests
# ============================================================================


def test_run_bundle_passes_when_all_steps_pass(tmp_path, monkeypatch):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module.lock_check, '_run', lambda **_kwargs: 0)
    monkeypatch.setattr(module.youtrack_poc, '_run', lambda _args: 0)
    monkeypatch.setattr(module.reconcile, '_run', lambda _args: 0)

    args = SimpleNamespace(
        profile='agentic-team',
        stage='plan',
        source_provider='gitlab',
        target_provider='youtrack',
        env_file='.config/env/tools/.env.tools.local',
        no_env_file=True,
        check_live=False,
        timeout_seconds=5,
        strict_readiness=True,
        continue_on_failure=True,
        output_json='var/artifacts/work_tracking/cutover.json',
    )
    exit_code = module._run(args)  # noqa: SLF001
    output = tmp_path / Path(args.output_json)
    payload = json.loads(output.read_text(encoding='utf-8'))

    assert exit_code == 0
    assert payload['summary']['status'] == 'pass'
    assert payload['summary']['failed_count'] == 0
    assert len(payload['steps']) == 3


def test_run_bundle_fail_fast_stops_after_first_failure(tmp_path, monkeypatch):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module.lock_check, '_run', lambda **_kwargs: 1)
    monkeypatch.setattr(module.youtrack_poc, '_run', lambda _args: 0)
    monkeypatch.setattr(module.reconcile, '_run', lambda _args: 0)

    args = SimpleNamespace(
        profile='agentic-team',
        stage='plan',
        source_provider='gitlab',
        target_provider='youtrack',
        env_file='.config/env/tools/.env.tools.local',
        no_env_file=True,
        check_live=False,
        timeout_seconds=5,
        strict_readiness=True,
        continue_on_failure=False,
        output_json='var/artifacts/work_tracking/cutover.json',
    )
    exit_code = module._run(args)  # noqa: SLF001
    output = tmp_path / Path(args.output_json)
    payload = json.loads(output.read_text(encoding='utf-8'))

    assert exit_code == 1
    assert payload['summary']['failed_count'] == 1
    assert payload['summary']['failed_steps'] == ['control_plane_lock']
    assert len(payload['steps']) == 1


def test_run_bundle_continue_on_failure_records_all_failures(tmp_path, monkeypatch):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module.lock_check, '_run', lambda **_kwargs: 1)
    monkeypatch.setattr(module.youtrack_poc, '_run', lambda _args: 0)
    monkeypatch.setattr(module.reconcile, '_run', lambda _args: 1)

    args = SimpleNamespace(
        profile='agentic-team',
        stage='plan',
        source_provider='gitlab',
        target_provider='youtrack',
        env_file='.config/env/tools/.env.tools.local',
        no_env_file=True,
        check_live=False,
        timeout_seconds=5,
        strict_readiness=True,
        continue_on_failure=True,
        output_json='var/artifacts/work_tracking/cutover.json',
    )
    exit_code = module._run(args)  # noqa: SLF001
    output = tmp_path / Path(args.output_json)
    payload = json.loads(output.read_text(encoding='utf-8'))

    assert exit_code == 1
    assert payload['summary']['failed_count'] == 2
    assert payload['summary']['failed_steps'] == ['control_plane_lock', 'dual_track_reconcile']
    assert len(payload['steps']) == 3
