"""Tests for scripts.run.run_work_tracking_stability_window."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

from scripts.run import run_work_tracking_stability_window as module
from tests._json import load_json_mapping_file
from tests._json import write_json_mapping_file
from tests._json import write_jsonl_documents_file

# ============================================================================
# Helpers
# ============================================================================


def _args(**overrides):
    payload = {
        'source_provider': 'youtrack',
        'target_provider': 'gitlab',
        'required_runs': 3,
        'max_allowed_drift': 0,
        'require_ok_status': True,
        'run_daily_reconcile': False,
        'daily_exit_on_drift': False,
        'max_diffs': 50,
        'env_file': '.config/env/tools/.env.tools.local',
        'no_env_file': True,
        'use_mcp_auth_token_fallback': True,
        'run_id': 'window-001',
        'daily_index_file': 'var/artifacts/work_tracking/reconcile_daily/index.jsonl',
        'daily_archive_dir': 'var/artifacts/work_tracking/reconcile_daily',
        'daily_latest_output_json': 'var/artifacts/work_tracking/dual_track_reconcile.daily.json',
        'output_json': 'var/artifacts/work_tracking/stability_window/latest.json',
        'archive_dir': 'var/artifacts/work_tracking/stability_window/archive',
        'report_index_file': 'var/artifacts/work_tracking/stability_window/index.jsonl',
    }
    payload.update(overrides)
    return SimpleNamespace(**payload)


def _write_index(path: Path, rows):
    write_jsonl_documents_file(path, rows, ensure_ascii=True, ensure_parent=True)


# ============================================================================
# Tests
# ============================================================================


def test_run_passes_when_recent_window_is_stable(tmp_path, monkeypatch):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    index_path = tmp_path / 'var/artifacts/work_tracking/reconcile_daily/index.jsonl'
    _write_index(
        index_path,
        [
            {'run_id': 'r1', 'status': 'ok', 'drift_count': 0, 'exit_code': 0},
            {'run_id': 'r2', 'status': 'ok', 'drift_count': 0, 'exit_code': 0},
            {'run_id': 'r3', 'status': 'ok', 'drift_count': 0, 'exit_code': 0},
        ],
    )
    args = _args(required_runs=3, run_daily_reconcile=False)
    exit_code = module._run(args)  # noqa: SLF001

    report_path = tmp_path / args.output_json
    payload = load_json_mapping_file(report_path)

    assert exit_code == 0
    assert payload['summary']['status'] == 'pass'
    assert payload['summary']['failed_criteria'] == []
    assert payload['evaluation']['evaluated_runs'] == 3
    assert payload['evaluation']['peak_drift'] == 0


def test_run_fails_when_runs_are_insufficient(tmp_path, monkeypatch):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    index_path = tmp_path / 'var/artifacts/work_tracking/reconcile_daily/index.jsonl'
    _write_index(
        index_path,
        [
            {'run_id': 'r1', 'status': 'ok', 'drift_count': 0, 'exit_code': 0},
        ],
    )
    args = _args(required_runs=3, run_daily_reconcile=False)
    exit_code = module._run(args)  # noqa: SLF001

    report_path = tmp_path / args.output_json
    payload = load_json_mapping_file(report_path)

    assert exit_code == 1
    assert payload['summary']['status'] == 'blocked'
    assert 'enough_runs' in payload['summary']['failed_criteria']
    assert payload['evaluation']['available_runs'] == 1
    assert payload['evaluation']['evaluated_runs'] == 1


def test_run_executes_daily_reconcile_with_expected_options(tmp_path, monkeypatch):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    captured = {}

    def _fake_daily(args):  # noqa: ANN001
        captured['source_provider'] = args.source_provider
        captured['target_provider'] = args.target_provider
        captured['max_diffs'] = args.max_diffs
        captured['exit_on_drift'] = args.exit_on_drift
        captured['env_file'] = args.env_file
        captured['no_env_file'] = args.no_env_file
        captured['use_mcp_auth_token_fallback'] = args.use_mcp_auth_token_fallback
        captured['run_id'] = args.run_id
        index_path = tmp_path / str(args.index_file)
        _write_index(
            index_path,
            [
                {
                    'run_id': args.run_id,
                    'status': 'ok',
                    'drift_count': 0,
                    'exit_code': 0,
                }
            ],
        )
        output_path = tmp_path / str(args.latest_output_json)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        write_json_mapping_file(
            output_path,
            {'summary': {'status': 'ok', 'drift_count': 0}},
            indent=None,
            ensure_ascii=True,
        )
        return 0

    monkeypatch.setattr(module.daily, '_run', _fake_daily)

    args = _args(
        run_daily_reconcile=True,
        daily_exit_on_drift=True,
        required_runs=1,
        run_id='window-002',
        max_diffs=77,
        no_env_file=False,
        use_mcp_auth_token_fallback=False,
        env_file='.config/env/tools/.env.test',
    )
    exit_code = module._run(args)  # noqa: SLF001

    assert exit_code == 0
    assert captured == {
        'source_provider': 'youtrack',
        'target_provider': 'gitlab',
        'max_diffs': 77,
        'exit_on_drift': True,
        'env_file': '.config/env/tools/.env.test',
        'no_env_file': False,
        'use_mcp_auth_token_fallback': False,
        'run_id': 'window-002',
    }


def test_run_fails_when_window_contains_drift(tmp_path, monkeypatch):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    index_path = tmp_path / 'var/artifacts/work_tracking/reconcile_daily/index.jsonl'
    _write_index(
        index_path,
        [
            {'run_id': 'r1', 'status': 'ok', 'drift_count': 0, 'exit_code': 0},
            {'run_id': 'r2', 'status': 'ok', 'drift_count': 2, 'exit_code': 0},
            {'run_id': 'r3', 'status': 'ok', 'drift_count': 0, 'exit_code': 0},
        ],
    )
    args = _args(required_runs=3, max_allowed_drift=0, run_daily_reconcile=False)
    exit_code = module._run(args)  # noqa: SLF001

    report_path = tmp_path / args.output_json
    payload = load_json_mapping_file(report_path)

    assert exit_code == 1
    assert payload['summary']['status'] == 'blocked'
    assert payload['summary']['peak_drift'] == 2
    assert 'drift_within_limit' in payload['summary']['failed_criteria']
