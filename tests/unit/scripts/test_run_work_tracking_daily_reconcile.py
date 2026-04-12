"""Tests for scripts.run.run_work_tracking_daily_reconcile."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

from scripts.run import run_work_tracking_daily_reconcile as module
from tests._json import parse_json_mapping_text
from tests._json import write_json_document_file

# ============================================================================
# Helpers
# ============================================================================


def _args(**overrides):
    payload = {
        'source_provider': 'gitlab',
        'target_provider': 'youtrack',
        'max_diffs': 20,
        'exit_on_drift': True,
        'env_file': '.config/env/tools/.env.tools.local',
        'no_env_file': True,
        'use_mcp_auth_token_fallback': True,
        'run_id': 'daily-001',
        'archive_dir': 'var/artifacts/work_tracking/reconcile_daily',
        'latest_output_json': 'var/artifacts/work_tracking/dual_track_reconcile.daily.json',
        'index_file': 'var/artifacts/work_tracking/reconcile_daily/index.jsonl',
    }
    payload.update(overrides)
    return SimpleNamespace(**payload)


# ============================================================================
# Tests
# ============================================================================


def test_run_archives_latest_and_index(tmp_path, monkeypatch):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    def _fake_reconcile(args):  # noqa: ANN001
        output = Path(args.output_json)
        output.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            'summary': {
                'status': 'ok',
                'drift_count': 0,
            }
        }
        write_json_document_file(output, payload, indent=None, ensure_ascii=True)
        return 0

    monkeypatch.setattr(module.reconcile, '_run', _fake_reconcile)
    args = _args()
    exit_code = module._run(args)  # noqa: SLF001

    archive = tmp_path / args.archive_dir / 'dual_track_reconcile.daily-001.json'
    latest = tmp_path / args.latest_output_json
    index = tmp_path / args.index_file

    assert exit_code == 0
    assert archive.is_file()
    assert latest.is_file()
    assert latest.read_text(encoding='utf-8') == archive.read_text(encoding='utf-8')
    rows = [line for line in index.read_text(encoding='utf-8').splitlines() if line.strip()]
    assert len(rows) == 1
    entry = parse_json_mapping_text(rows[0])
    assert entry['run_id'] == 'daily-001'
    assert entry['status'] == 'ok'
    assert entry['drift_count'] == 0
    assert entry['exit_code'] == 0
    assert entry['archive_path'].endswith('dual_track_reconcile.daily-001.json')
    assert entry['latest_path'] == 'var/artifacts/work_tracking/dual_track_reconcile.daily.json'


def test_run_records_non_zero_exit_and_drift(tmp_path, monkeypatch):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    def _fake_reconcile(args):  # noqa: ANN001
        output = Path(args.output_json)
        output.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            'summary': {
                'status': 'drift',
                'drift_count': 3,
            }
        }
        write_json_document_file(output, payload, indent=None, ensure_ascii=True)
        return 1

    monkeypatch.setattr(module.reconcile, '_run', _fake_reconcile)
    args = _args(run_id='daily-002')
    exit_code = module._run(args)  # noqa: SLF001

    index = tmp_path / args.index_file
    rows = [line for line in index.read_text(encoding='utf-8').splitlines() if line.strip()]
    entry = parse_json_mapping_text(rows[-1])

    assert exit_code == 1
    assert entry['run_id'] == 'daily-002'
    assert entry['status'] == 'drift'
    assert entry['drift_count'] == 3
    assert entry['exit_code'] == 1


def test_run_passes_reconcile_options(tmp_path, monkeypatch):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    captured = {}

    def _fake_reconcile(args):  # noqa: ANN001
        captured['source_provider'] = args.source_provider
        captured['target_provider'] = args.target_provider
        captured['max_diffs'] = args.max_diffs
        captured['exit_on_drift'] = args.exit_on_drift
        captured['env_file'] = args.env_file
        captured['no_env_file'] = args.no_env_file
        captured['use_mcp_auth_token_fallback'] = args.use_mcp_auth_token_fallback
        output = Path(args.output_json)
        output.parent.mkdir(parents=True, exist_ok=True)
        write_json_document_file(
            output,
            {'summary': {'status': 'ok', 'drift_count': 0}},
            indent=None,
            ensure_ascii=True,
        )
        return 0

    monkeypatch.setattr(module.reconcile, '_run', _fake_reconcile)
    args = _args(
        source_provider='control_plane',
        target_provider='youtrack',
        max_diffs=99,
        exit_on_drift=False,
        env_file='.config/env/tools/.env.daily',
        no_env_file=False,
        use_mcp_auth_token_fallback=False,
    )
    exit_code = module._run(args)  # noqa: SLF001

    assert exit_code == 0
    assert captured == {
        'source_provider': 'control_plane',
        'target_provider': 'youtrack',
        'max_diffs': 99,
        'exit_on_drift': False,
        'env_file': '.config/env/tools/.env.daily',
        'no_env_file': False,
        'use_mcp_auth_token_fallback': False,
    }
