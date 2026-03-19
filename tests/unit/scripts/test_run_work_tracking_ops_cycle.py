"""Tests for scripts.run.run_work_tracking_ops_cycle."""

# ============================================================================
# Imports
# ============================================================================

import json
from types import SimpleNamespace

from scripts.run import run_work_tracking_ops_cycle as module

# ============================================================================
# Helpers
# ============================================================================


def _args(**overrides):
    payload = {
        'source_provider': 'youtrack',
        'target_provider': 'gitlab',
        'run_daily_reconcile': True,
        'run_stability_window': True,
        'run_master_switch_snapshot': True,
        'daily_exit_on_drift': False,
        'stability_required_runs': 5,
        'stability_max_allowed_drift': 0,
        'stability_require_ok_status': True,
        'snapshot_primary_provider': '',
        'snapshot_secondary_provider': '',
        'snapshot_require_ready': True,
        'snapshot_allow_drift': True,
        'snapshot_continue_on_failure': True,
        'snapshot_run_cutover_dry_run': False,
        'continue_on_failure': True,
        'env_file': '.config/env/tools/.env.tools.local',
        'no_env_file': True,
        'use_mcp_auth_token_fallback': True,
        'run_id': 'ops-001',
        'output_json': 'var/artifacts/work_tracking/ops_cycle/latest.json',
        'archive_dir': 'var/artifacts/work_tracking/ops_cycle/archive',
        'index_file': 'var/artifacts/work_tracking/ops_cycle/index.ndjson',
    }
    payload.update(overrides)
    return SimpleNamespace(**payload)


# ============================================================================
# Tests
# ============================================================================


def test_run_ops_cycle_executes_all_steps_and_writes_reports(tmp_path, monkeypatch):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    calls = []

    def _fake_daily(args):  # noqa: ANN001
        calls.append(('daily', args.source_provider, args.target_provider))
        return 0

    def _fake_stability(args):  # noqa: ANN001
        calls.append(('stability', args.source_provider, args.target_provider))
        return 0

    def _fake_snapshot(args):  # noqa: ANN001
        calls.append(('snapshot', args.primary_provider, args.secondary_provider))
        return 0

    monkeypatch.setattr(module.daily_reconcile, '_run', _fake_daily)
    monkeypatch.setattr(module.stability_window, '_run', _fake_stability)
    monkeypatch.setattr(module.master_switch_snapshot, '_run', _fake_snapshot)

    args = _args()
    exit_code = module._run(args)  # noqa: SLF001

    latest = tmp_path / args.output_json
    archive = tmp_path / args.archive_dir / 'ops_cycle.ops-001.json'
    index = tmp_path / args.index_file

    assert exit_code == 0
    assert calls == [
        ('daily', 'youtrack', 'gitlab'),
        ('stability', 'youtrack', 'gitlab'),
        ('snapshot', 'youtrack', 'gitlab'),
    ]
    assert latest.is_file()
    assert archive.is_file()
    report = json.loads(latest.read_text(encoding='utf-8'))
    assert report['summary']['status'] == 'pass'
    assert report['summary']['step_count'] == 3
    row = json.loads(index.read_text(encoding='utf-8').strip())
    assert row['status'] == 'pass'
    assert row['failed_count'] == 0


def test_run_ops_cycle_snapshot_uses_provider_aligned_cutover_profile(tmp_path, monkeypatch):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    captured = {'cutover_profile': ''}
    monkeypatch.setattr(module.daily_reconcile, '_run', lambda _args: 0)
    monkeypatch.setattr(module.stability_window, '_run', lambda _args: 0)

    def _fake_snapshot(args):  # noqa: ANN001
        captured['cutover_profile'] = str(args.cutover_profile)
        return 0

    monkeypatch.setattr(module.master_switch_snapshot, '_run', _fake_snapshot)
    args = _args(source_provider='gitlab', target_provider='youtrack')
    exit_code = module._run(args)  # noqa: SLF001

    assert exit_code == 0
    assert captured['cutover_profile'] == 'agentic-team-gitlab'


def test_run_ops_cycle_fail_fast_stops_on_first_failure(tmp_path, monkeypatch):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    calls = []

    def _fake_daily(args):  # noqa: ANN001
        calls.append('daily')
        return 1

    def _fake_stability(args):  # noqa: ANN001
        calls.append('stability')
        return 0

    monkeypatch.setattr(module.daily_reconcile, '_run', _fake_daily)
    monkeypatch.setattr(module.stability_window, '_run', _fake_stability)
    monkeypatch.setattr(module.master_switch_snapshot, '_run', lambda _args: 0)

    args = _args(continue_on_failure=False)
    exit_code = module._run(args)  # noqa: SLF001
    latest = tmp_path / args.output_json
    report = json.loads(latest.read_text(encoding='utf-8'))

    assert exit_code == 1
    assert calls == ['daily']
    assert report['summary']['status'] == 'blocked'
    assert report['summary']['failed_steps'] == ['daily_reconcile']


def test_run_ops_cycle_continue_on_failure_runs_remaining_steps(tmp_path, monkeypatch):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    calls = []

    monkeypatch.setattr(
        module.daily_reconcile,
        '_run',
        lambda _args: calls.append('daily') or 1,  # noqa: ARG005
    )
    monkeypatch.setattr(
        module.stability_window,
        '_run',
        lambda _args: calls.append('stability') or 0,  # noqa: ARG005
    )
    monkeypatch.setattr(
        module.master_switch_snapshot,
        '_run',
        lambda _args: calls.append('snapshot') or 0,  # noqa: ARG005
    )

    args = _args(continue_on_failure=True)
    exit_code = module._run(args)  # noqa: SLF001
    latest = tmp_path / args.output_json
    report = json.loads(latest.read_text(encoding='utf-8'))

    assert exit_code == 1
    assert calls == ['daily', 'stability', 'snapshot']
    assert report['summary']['status'] == 'blocked'
    assert report['summary']['failed_count'] == 1


def test_run_ops_cycle_skips_snapshot_when_disabled(tmp_path, monkeypatch):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    calls = []

    monkeypatch.setattr(
        module.daily_reconcile,
        '_run',
        lambda _args: calls.append('daily') or 0,  # noqa: ARG005
    )
    monkeypatch.setattr(
        module.stability_window,
        '_run',
        lambda _args: calls.append('stability') or 0,  # noqa: ARG005
    )
    monkeypatch.setattr(
        module.master_switch_snapshot,
        '_run',
        lambda _args: calls.append('snapshot') or 0,  # noqa: ARG005
    )

    args = _args(run_master_switch_snapshot=False)
    exit_code = module._run(args)  # noqa: SLF001
    report = json.loads((tmp_path / args.output_json).read_text(encoding='utf-8'))

    assert exit_code == 0
    assert calls == ['daily', 'stability']
    assert report['summary']['step_count'] == 2
    assert all(item['name'] != 'master_switch_snapshot' for item in report['steps'])
