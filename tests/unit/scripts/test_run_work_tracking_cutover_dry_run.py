"""Tests for scripts.run.run_work_tracking_cutover_dry_run."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

from scripts.run import run_work_tracking_cutover_dry_run as module
from tests._json import load_json_mapping_file
from tests._json import write_json_document_file

# ============================================================================
# Helpers
# ============================================================================


def _args(**overrides):
    payload = {
        'profile': 'agentic-team',
        'stage': 'plan',
        'source_provider': 'gitlab',
        'target_provider': 'youtrack',
        'env_file': '.config/env/tools/.env.tools.local',
        'no_env_file': True,
        'check_live': False,
        'timeout_seconds': 5,
        'strict_readiness': True,
        'allow_reconcile_drift': False,
        'mirror_apply': False,
        'mirror_prune_stale': False,
        'continue_on_failure': True,
        'output_json': 'var/artifacts/work_tracking/cutover.json',
        'use_mcp_auth_token_fallback': True,
    }
    payload.update(overrides)
    return SimpleNamespace(**payload)


# ============================================================================
# Tests
# ============================================================================


def test_run_bundle_passes_when_all_steps_pass(tmp_path, monkeypatch):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module.lock_check, '_run', lambda **_kwargs: 0)
    monkeypatch.setattr(module.provider_check, '_run', lambda _args: 0)
    monkeypatch.setattr(module.youtrack_poc, '_run', lambda _args: 0)
    monkeypatch.setattr(module.state_mirror, '_run', lambda _args: 0)
    monkeypatch.setattr(module.reconcile, '_run', lambda _args: 0)

    args = _args()
    exit_code = module._run(args)  # noqa: SLF001
    output = tmp_path / Path(args.output_json)
    payload = load_json_mapping_file(output)

    assert exit_code == 0
    assert payload['summary']['status'] == 'pass'
    assert payload['summary']['failed_count'] == 0
    assert len(payload['steps']) == 6


def test_run_bundle_fail_fast_stops_after_first_failure(tmp_path, monkeypatch):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module.lock_check, '_run', lambda **_kwargs: 1)
    monkeypatch.setattr(module.provider_check, '_run', lambda _args: 0)
    monkeypatch.setattr(module.youtrack_poc, '_run', lambda _args: 0)
    monkeypatch.setattr(module.state_mirror, '_run', lambda _args: 0)
    monkeypatch.setattr(module.reconcile, '_run', lambda _args: 0)

    args = _args(continue_on_failure=False)
    exit_code = module._run(args)  # noqa: SLF001
    output = tmp_path / Path(args.output_json)
    payload = load_json_mapping_file(output)

    assert exit_code == 1
    assert payload['summary']['failed_count'] == 1
    assert payload['summary']['failed_steps'] == ['control_plane_lock']
    assert len(payload['steps']) == 1


def test_run_bundle_continue_on_failure_records_all_failures(tmp_path, monkeypatch):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module.lock_check, '_run', lambda **_kwargs: 1)
    monkeypatch.setattr(module.provider_check, '_run', lambda _args: 0)
    monkeypatch.setattr(module.youtrack_poc, '_run', lambda _args: 0)
    monkeypatch.setattr(module.state_mirror, '_run', lambda _args: 0)
    monkeypatch.setattr(module.reconcile, '_run', lambda _args: 1)

    args = _args()
    exit_code = module._run(args)  # noqa: SLF001
    output = tmp_path / Path(args.output_json)
    payload = load_json_mapping_file(output)

    assert exit_code == 1
    assert payload['summary']['failed_count'] == 2
    assert payload['summary']['failed_steps'] == ['control_plane_lock', 'dual_track_reconcile']
    assert len(payload['steps']) == 6


def test_run_bundle_allows_drift_when_configured(tmp_path, monkeypatch):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module.lock_check, '_run', lambda **_kwargs: 0)
    monkeypatch.setattr(module.provider_check, '_run', lambda _args: 0)
    monkeypatch.setattr(module.youtrack_poc, '_run', lambda _args: 0)
    monkeypatch.setattr(module.state_mirror, '_run', lambda _args: 0)

    def _fake_reconcile(args):  # noqa: ANN001
        _ = args
        payload = {
            'summary': {
                'drift_count': 4,
                'errors': [],
            }
        }
        output = tmp_path / 'var/artifacts/work_tracking/dual_track_reconcile.cutover.json'
        output.parent.mkdir(parents=True, exist_ok=True)
        write_json_document_file(output, payload, indent=None, ensure_ascii=True)
        return 1

    monkeypatch.setattr(module.reconcile, '_run', _fake_reconcile)

    args = _args(allow_reconcile_drift=True)
    exit_code = module._run(args)  # noqa: SLF001
    output = tmp_path / Path(args.output_json)
    payload = load_json_mapping_file(output)

    assert exit_code == 0
    assert payload['summary']['status'] == 'pass_with_drift'
    assert payload['summary']['failed_count'] == 0
    assert payload['steps'][-1]['status'] == 'pass_with_drift'
    assert payload['steps'][-1]['drift_count'] == 4


def test_run_bundle_defaults_profile_from_source_provider(tmp_path, monkeypatch):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    captured = {'source_mcp_profile': '', 'poc_profile': ''}
    monkeypatch.setattr(module.lock_check, '_run', lambda **_kwargs: 0)

    def _fake_provider(args):  # noqa: ANN001
        if args.mcp_profile:
            captured['source_mcp_profile'] = str(args.mcp_profile)
        return 0

    def _fake_poc(args):  # noqa: ANN001
        captured['poc_profile'] = str(args.profile)
        return 0

    monkeypatch.setattr(module.provider_check, '_run', _fake_provider)
    monkeypatch.setattr(module.youtrack_poc, '_run', _fake_poc)
    monkeypatch.setattr(module.state_mirror, '_run', lambda _args: 0)
    monkeypatch.setattr(module.reconcile, '_run', lambda _args: 0)

    args = _args(profile='', source_provider='gitlab', target_provider='youtrack')
    exit_code = module._run(args)  # noqa: SLF001
    payload = load_json_mapping_file(tmp_path / Path(args.output_json))

    assert exit_code == 0
    assert payload['profile'] == 'agentic-team-gitlab'
    assert captured['source_mcp_profile'] == 'agentic-team-gitlab'
    assert captured['poc_profile'] == 'agentic-team-gitlab'


def test_run_bundle_passes_env_overlay_flags_to_all_steps(tmp_path, monkeypatch):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    captured = {'lock': {}, 'provider': [], 'poc': {}, 'mirror': {}, 'reconcile': {}}

    def _fake_lock(**kwargs):  # noqa: ANN003
        captured['lock'] = dict(kwargs)
        return 0

    def _fake_poc(args):  # noqa: ANN001
        captured['poc'] = {
            'env_file': args.env_file,
            'no_env_file': args.no_env_file,
            'use_mcp_auth_token_fallback': args.use_mcp_auth_token_fallback,
        }
        return 0

    def _fake_provider(args):  # noqa: ANN001
        captured['provider'].append(
            {
                'provider': args.provider,
                'require_ready': args.require_ready,
                'mcp_profile': args.mcp_profile,
            }
        )
        return 0

    def _fake_mirror(args):  # noqa: ANN001
        captured['mirror'] = {
            'env_file': args.env_file,
            'no_env_file': args.no_env_file,
            'use_mcp_auth_token_fallback': args.use_mcp_auth_token_fallback,
            'apply': args.apply,
            'prune_stale': args.prune_stale,
        }
        return 0

    def _fake_reconcile(args):  # noqa: ANN001
        captured['reconcile'] = {
            'env_file': args.env_file,
            'no_env_file': args.no_env_file,
            'use_mcp_auth_token_fallback': args.use_mcp_auth_token_fallback,
        }
        return 0

    monkeypatch.setattr(module.lock_check, '_run', _fake_lock)
    monkeypatch.setattr(module.provider_check, '_run', _fake_provider)
    monkeypatch.setattr(module.youtrack_poc, '_run', _fake_poc)
    monkeypatch.setattr(module.state_mirror, '_run', _fake_mirror)
    monkeypatch.setattr(module.reconcile, '_run', _fake_reconcile)

    args = _args(
        env_file='.config/env/tools/.env.test',
        no_env_file=False,
        use_mcp_auth_token_fallback=False,
    )
    exit_code = module._run(args)  # noqa: SLF001

    assert exit_code == 0
    assert captured['lock']['env_file'] == '.config/env/tools/.env.test'
    assert captured['lock']['no_env_file'] is False
    assert captured['lock']['use_mcp_auth_token_fallback'] is False
    assert captured['poc'] == {
        'env_file': '.config/env/tools/.env.test',
        'no_env_file': False,
        'use_mcp_auth_token_fallback': False,
    }
    assert len(captured['provider']) == 2
    assert all(item['require_ready'] is True for item in captured['provider'])
    assert sorted(item['mcp_profile'] or '' for item in captured['provider']) == [
        '',
        'agentic-team',
    ]
    assert captured['mirror'] == {
        'env_file': '.config/env/tools/.env.test',
        'no_env_file': False,
        'use_mcp_auth_token_fallback': False,
        'apply': False,
        'prune_stale': False,
    }
    assert captured['reconcile'] == {
        'env_file': '.config/env/tools/.env.test',
        'no_env_file': False,
        'use_mcp_auth_token_fallback': False,
    }
