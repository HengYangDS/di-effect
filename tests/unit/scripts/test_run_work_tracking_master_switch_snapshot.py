"""Tests for scripts.run.run_work_tracking_master_switch_snapshot."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

from scripts.run import run_work_tracking_master_switch_snapshot as module
from tests._json import load_json_mapping_file
from tests._json import load_jsonl_documents
from tests._json import write_json_document_file

# ============================================================================
# Helpers
# ============================================================================


def _args(**overrides):
    payload = {
        'primary_provider': 'youtrack',
        'secondary_provider': 'gitlab',
        'require_ready': True,
        'allow_drift': True,
        'continue_on_failure': True,
        'mirror_apply': False,
        'mirror_prune_stale': False,
        'run_cutover_dry_run': False,
        'cutover_profile': 'agentic-team',
        'cutover_stage': 'plan',
        'cutover_check_live': False,
        'cutover_timeout_seconds': 5,
        'cutover_strict_readiness': True,
        'env_file': '.config/env/tools/.env.tools.local',
        'no_env_file': False,
        'use_mcp_auth_token_fallback': True,
        'run_id': 'switch-001',
        'artifact_root': 'var/artifacts/work_tracking/master_switch_drill/runs',
        'archive_dir': 'var/artifacts/work_tracking/master_switch_drill/archive',
        'latest_output_json': 'var/artifacts/work_tracking/master_switch_drill/latest.json',
        'index_file': 'var/artifacts/work_tracking/master_switch_drill/index.jsonl',
    }
    payload.update(overrides)
    return SimpleNamespace(**payload)


# ============================================================================
# Tests
# ============================================================================


def test_run_snapshot_archives_and_indexes(tmp_path, monkeypatch):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    captured = {}

    def _fake_drill(args):  # noqa: ANN001
        captured['artifact_dir'] = args.artifact_dir
        payload = {
            'primary_provider': args.primary_provider,
            'secondary_provider': args.secondary_provider,
            'summary': {
                'status': 'pass',
                'step_count': 6,
                'failed_count': 0,
            },
        }
        path = Path(args.output_json)
        path.parent.mkdir(parents=True, exist_ok=True)
        write_json_document_file(path, payload, indent=None, ensure_ascii=True)
        return 0

    monkeypatch.setattr(module.master_switch_drill, '_run', _fake_drill)

    args = _args()
    exit_code = module._run(args)  # noqa: SLF001

    archive = tmp_path / args.archive_dir / 'master_switch_drill.switch-001.json'
    latest = tmp_path / args.latest_output_json
    index = tmp_path / args.index_file

    assert exit_code == 0
    assert archive.is_file()
    assert latest.is_file()
    assert index.is_file()
    assert captured['artifact_dir'].endswith('/switch-001')

    latest_payload = load_json_mapping_file(latest)
    assert latest_payload['summary']['status'] == 'pass'
    index_row = load_jsonl_documents(index)[0]
    assert index_row['run_id'] == 'switch-001'
    assert index_row['status'] == 'pass'
    assert index_row['failed_count'] == 0
    assert index_row['archive_path'].endswith(
        'var/artifacts/work_tracking/master_switch_drill/archive/master_switch_drill.switch-001.json'
    )


def test_run_snapshot_propagates_nonzero_exit(tmp_path, monkeypatch):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    def _fake_drill(args):  # noqa: ANN001
        payload = {
            'primary_provider': args.primary_provider,
            'secondary_provider': args.secondary_provider,
            'summary': {
                'status': 'blocked',
                'step_count': 6,
                'failed_count': 2,
            },
        }
        path = Path(args.output_json)
        path.parent.mkdir(parents=True, exist_ok=True)
        write_json_document_file(path, payload, indent=None, ensure_ascii=True)
        return 1

    monkeypatch.setattr(module.master_switch_drill, '_run', _fake_drill)

    args = _args(run_id='switch-002')
    exit_code = module._run(args)  # noqa: SLF001
    index = tmp_path / args.index_file
    index_row = load_jsonl_documents(index)[0]

    assert exit_code == 1
    assert index_row['run_id'] == 'switch-002'
    assert index_row['status'] == 'blocked'
    assert index_row['failed_count'] == 2
    assert index_row['exit_code'] == 1


def test_run_snapshot_defaults_cutover_profile_from_primary_provider(tmp_path, monkeypatch):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    captured_profile = {'value': ''}

    def _fake_drill(args):  # noqa: ANN001
        captured_profile['value'] = str(args.cutover_profile)
        payload = {
            'primary_provider': args.primary_provider,
            'secondary_provider': args.secondary_provider,
            'summary': {
                'status': 'pass',
                'step_count': 6,
                'failed_count': 0,
            },
        }
        path = Path(args.output_json)
        path.parent.mkdir(parents=True, exist_ok=True)
        write_json_document_file(path, payload, indent=None, ensure_ascii=True)
        return 0

    monkeypatch.setattr(module.master_switch_drill, '_run', _fake_drill)
    args = _args(
        run_id='switch-003',
        primary_provider='gitlab',
        secondary_provider='youtrack',
        cutover_profile='',
    )
    exit_code = module._run(args)  # noqa: SLF001

    assert exit_code == 0
    assert captured_profile['value'] == 'agentic-team-gitlab'


def test_safe_id_normalizes_unfriendly_tokens():
    assert module._safe_id('switch:youtrack/gitlab') == 'switch_youtrack_gitlab'  # noqa: SLF001
    assert module._safe_id('') == 'master-switch'  # noqa: SLF001
