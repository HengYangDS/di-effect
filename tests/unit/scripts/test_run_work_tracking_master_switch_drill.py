"""Tests for scripts.run.run_work_tracking_master_switch_drill."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

from scripts.run import run_work_tracking_master_switch_drill as module
from tests._json import load_json_mapping_file
from tests._json import write_json_document_file

# ============================================================================
# Helpers
# ============================================================================


def _args(**overrides):
    payload = {
        'primary_provider': 'youtrack',
        'secondary_provider': 'gitlab',
        'require_ready': True,
        'allow_drift': False,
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
        'no_env_file': True,
        'use_mcp_auth_token_fallback': True,
        'output_json': 'var/artifacts/work_tracking/master_switch_drill.json',
        'artifact_dir': 'var/artifacts/work_tracking/master_switch_drill',
    }
    payload.update(overrides)
    return SimpleNamespace(**payload)


def _write_json(root: Path, relpath: str, payload: dict) -> None:
    path = root / relpath
    path.parent.mkdir(parents=True, exist_ok=True)
    write_json_document_file(path, payload, indent=None, ensure_ascii=True)


# ============================================================================
# Tests
# ============================================================================


def test_run_master_switch_drill_passes_with_forward_and_rollback(tmp_path, monkeypatch):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'resolve_work_provider_name', lambda value: str(value).lower())
    monkeypatch.setattr(
        module,
        'load_work_tracking_env_overlay',
        lambda **_kwargs: ({}, {'token_fallback_applied': False, 'url_fallback_applied': False}),
    )

    provider_calls = []
    reconcile_calls = []
    mirror_calls = []

    def _fake_provider(args):  # noqa: ANN001
        provider_calls.append((args.provider, args.enforce_single_master, args.allow_adapter_mode))
        return 0

    def _fake_provider_payload(_provider, **_kwargs):  # noqa: ANN001
        return {'ready': True, 'violations': []}

    def _fake_reconcile(args):  # noqa: ANN001
        reconcile_calls.append((args.source_provider, args.target_provider))
        _write_json(
            tmp_path,
            str(args.output_json),
            {'summary': {'drift_count': 0, 'errors': [], 'status': 'ok'}},
        )
        return 0

    def _fake_mirror(args):  # noqa: ANN001
        mirror_calls.append((args.source_provider, args.target_provider, args.apply))
        _write_json(
            tmp_path,
            str(args.report_json),
            {'metrics': {'planned_actions': 3, 'failed_actions': 0}},
        )
        return 0

    monkeypatch.setattr(module.provider_check, '_run', _fake_provider)
    monkeypatch.setattr(
        module.provider_check,
        'resolve_control_plane_lock_status',
        _fake_provider_payload,
    )
    monkeypatch.setattr(module.reconcile, '_run', _fake_reconcile)
    monkeypatch.setattr(module.state_mirror, '_run', _fake_mirror)

    args = _args()
    exit_code = module._run(args)  # noqa: SLF001
    payload = load_json_mapping_file(tmp_path / Path(args.output_json))

    assert exit_code == 0
    assert payload['summary']['status'] == 'pass'
    assert payload['summary']['failed_count'] == 0
    assert payload['summary']['step_count'] == 6
    assert [str(step['name']) for step in payload['steps']] == [
        'provider_status',
        'dual_track_reconcile',
        'state_mirror',
        'provider_status',
        'dual_track_reconcile',
        'state_mirror',
    ]
    assert [str(step['lane']) for step in payload['steps']] == [
        'forward',
        'forward',
        'forward',
        'rollback',
        'rollback',
        'rollback',
    ]
    assert provider_calls == [
        ('youtrack', True, False),
        ('gitlab', False, True),
    ]
    assert reconcile_calls == [
        ('youtrack', 'gitlab'),
        ('gitlab', 'youtrack'),
    ]
    assert mirror_calls == [
        ('youtrack', 'gitlab', False),
        ('gitlab', 'youtrack', False),
    ]


def test_run_master_switch_drill_fail_fast_stops_on_first_failure(tmp_path, monkeypatch):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'resolve_work_provider_name', lambda value: str(value).lower())
    monkeypatch.setattr(
        module,
        'load_work_tracking_env_overlay',
        lambda **_kwargs: ({}, {'token_fallback_applied': False, 'url_fallback_applied': False}),
    )
    monkeypatch.setattr(module.provider_check, '_run', lambda _args: 1)
    monkeypatch.setattr(
        module.provider_check,
        'resolve_control_plane_lock_status',
        lambda _provider, **_kwargs: {'ready': False, 'violations': ['not ready']},
    )
    monkeypatch.setattr(module.reconcile, '_run', lambda _args: 0)
    monkeypatch.setattr(module.state_mirror, '_run', lambda _args: 0)

    args = _args(continue_on_failure=False)
    exit_code = module._run(args)  # noqa: SLF001
    payload = load_json_mapping_file(tmp_path / Path(args.output_json))

    assert exit_code == 1
    assert payload['summary']['failed_count'] == 1
    assert payload['summary']['failed_steps'] == ['forward:provider_status']
    assert payload['summary']['step_count'] == 1


def test_run_master_switch_drill_continue_on_failure_collects_all_steps(tmp_path, monkeypatch):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'resolve_work_provider_name', lambda value: str(value).lower())
    monkeypatch.setattr(
        module,
        'load_work_tracking_env_overlay',
        lambda **_kwargs: ({}, {'token_fallback_applied': False, 'url_fallback_applied': False}),
    )

    def _provider(args):  # noqa: ANN001
        _ = args
        return 1

    monkeypatch.setattr(module.provider_check, '_run', _provider)
    monkeypatch.setattr(
        module.provider_check,
        'resolve_control_plane_lock_status',
        lambda _provider, **_kwargs: {'ready': True, 'violations': []},
    )

    def _reconcile(args):  # noqa: ANN001
        _write_json(
            tmp_path,
            str(args.output_json),
            {'summary': {'drift_count': 0, 'errors': [], 'status': 'ok'}},
        )
        return 0

    def _mirror(args):  # noqa: ANN001
        _write_json(
            tmp_path,
            str(args.report_json),
            {'metrics': {'planned_actions': 2, 'failed_actions': 0}},
        )
        return 0

    monkeypatch.setattr(module.reconcile, '_run', _reconcile)
    monkeypatch.setattr(module.state_mirror, '_run', _mirror)

    args = _args(continue_on_failure=True)
    exit_code = module._run(args)  # noqa: SLF001
    payload = load_json_mapping_file(tmp_path / Path(args.output_json))

    assert exit_code == 1
    assert payload['summary']['step_count'] == 6
    assert payload['summary']['failed_count'] == 2
    assert payload['summary']['failed_steps'] == [
        'forward:provider_status',
        'rollback:provider_status',
    ]


def test_run_master_switch_drill_allow_drift_records_pass_with_drift(tmp_path, monkeypatch):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'resolve_work_provider_name', lambda value: str(value).lower())
    monkeypatch.setattr(
        module,
        'load_work_tracking_env_overlay',
        lambda **_kwargs: ({}, {'token_fallback_applied': False, 'url_fallback_applied': False}),
    )
    monkeypatch.setattr(module.provider_check, '_run', lambda _args: 0)
    monkeypatch.setattr(
        module.provider_check,
        'resolve_control_plane_lock_status',
        lambda _provider, **_kwargs: {'ready': True, 'violations': []},
    )

    def _reconcile(args):  # noqa: ANN001
        _write_json(
            tmp_path,
            str(args.output_json),
            {'summary': {'drift_count': 3, 'errors': [], 'status': 'drift'}},
        )
        return 0

    def _mirror(args):  # noqa: ANN001
        _write_json(
            tmp_path,
            str(args.report_json),
            {'metrics': {'planned_actions': 2, 'failed_actions': 0}},
        )
        return 0

    monkeypatch.setattr(module.reconcile, '_run', _reconcile)
    monkeypatch.setattr(module.state_mirror, '_run', _mirror)

    args = _args(allow_drift=True)
    exit_code = module._run(args)  # noqa: SLF001
    payload = load_json_mapping_file(tmp_path / Path(args.output_json))

    assert exit_code == 0
    assert payload['summary']['status'] == 'pass_with_drift'
    reconcile_steps = [step for step in payload['steps'] if step['name'] == 'dual_track_reconcile']
    assert len(reconcile_steps) == 2
    assert all(str(step['status']) == 'pass_with_drift' for step in reconcile_steps)
    assert all(int(step['drift_count']) == 3 for step in reconcile_steps)


def test_run_master_switch_drill_passes_env_flags_to_substeps(tmp_path, monkeypatch):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'resolve_work_provider_name', lambda value: str(value).lower())
    captured = {'overlay': {}, 'reconcile': [], 'mirror': [], 'cutover': []}

    def _resolve_overlay(  # noqa: ANN001
        *, root, env_file, no_env_file, use_mcp_auth_token_fallback, source_env=None
    ):
        _ = (root, source_env)
        captured['overlay'] = {
            'env_file': env_file,
            'no_env_file': no_env_file,
            'use_mcp_auth_token_fallback': use_mcp_auth_token_fallback,
        }
        return ({}, {'token_fallback_applied': False, 'url_fallback_applied': False})

    monkeypatch.setattr(module, 'load_work_tracking_env_overlay', _resolve_overlay)
    monkeypatch.setattr(module.provider_check, '_run', lambda _args: 0)
    monkeypatch.setattr(
        module.provider_check,
        'resolve_control_plane_lock_status',
        lambda _provider, **_kwargs: {'ready': True, 'violations': []},
    )

    def _reconcile(args):  # noqa: ANN001
        captured['reconcile'].append(
            {
                'env_file': args.env_file,
                'no_env_file': args.no_env_file,
                'use_mcp_auth_token_fallback': args.use_mcp_auth_token_fallback,
            }
        )
        _write_json(
            tmp_path,
            str(args.output_json),
            {'summary': {'drift_count': 0, 'errors': [], 'status': 'ok'}},
        )
        return 0

    def _mirror(args):  # noqa: ANN001
        captured['mirror'].append(
            {
                'env_file': args.env_file,
                'no_env_file': args.no_env_file,
                'use_mcp_auth_token_fallback': args.use_mcp_auth_token_fallback,
            }
        )
        _write_json(
            tmp_path,
            str(args.report_json),
            {'metrics': {'planned_actions': 1, 'failed_actions': 0}},
        )
        return 0

    def _cutover(args):  # noqa: ANN001
        captured['cutover'].append(
            {
                'env_file': args.env_file,
                'no_env_file': args.no_env_file,
                'use_mcp_auth_token_fallback': args.use_mcp_auth_token_fallback,
            }
        )
        _write_json(
            tmp_path,
            str(args.output_json),
            {'summary': {'failed_count': 0, 'status': 'pass'}},
        )
        return 0

    monkeypatch.setattr(module.reconcile, '_run', _reconcile)
    monkeypatch.setattr(module.state_mirror, '_run', _mirror)
    monkeypatch.setattr(module.cutover_dry_run, '_run', _cutover)

    args = _args(
        env_file='.config/env/tools/.env.test',
        no_env_file=False,
        use_mcp_auth_token_fallback=False,
        run_cutover_dry_run=True,
    )
    exit_code = module._run(args)  # noqa: SLF001

    assert exit_code == 0
    assert captured['overlay'] == {
        'env_file': '.config/env/tools/.env.test',
        'no_env_file': False,
        'use_mcp_auth_token_fallback': False,
    }
    assert len(captured['reconcile']) == 2
    assert all(item['env_file'] == '.config/env/tools/.env.test' for item in captured['reconcile'])
    assert all(item['no_env_file'] is False for item in captured['reconcile'])
    assert all(item['use_mcp_auth_token_fallback'] is False for item in captured['reconcile'])
    assert len(captured['mirror']) == 2
    assert all(item['env_file'] == '.config/env/tools/.env.test' for item in captured['mirror'])
    assert all(item['no_env_file'] is False for item in captured['mirror'])
    assert all(item['use_mcp_auth_token_fallback'] is False for item in captured['mirror'])
    assert len(captured['cutover']) == 2
    assert all(item['env_file'] == '.config/env/tools/.env.test' for item in captured['cutover'])
    assert all(item['no_env_file'] is False for item in captured['cutover'])
    assert all(item['use_mcp_auth_token_fallback'] is False for item in captured['cutover'])


def test_run_master_switch_drill_defaults_cutover_profile_from_primary_provider(
    tmp_path, monkeypatch
):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'resolve_work_provider_name', lambda value: str(value).lower())
    monkeypatch.setattr(
        module,
        'load_work_tracking_env_overlay',
        lambda **_kwargs: ({}, {'token_fallback_applied': False, 'url_fallback_applied': False}),
    )
    monkeypatch.setattr(module.provider_check, '_run', lambda _args: 0)
    monkeypatch.setattr(
        module.provider_check,
        'resolve_control_plane_lock_status',
        lambda _provider, **_kwargs: {'ready': True, 'violations': []},
    )
    monkeypatch.setattr(
        module.reconcile,
        '_run',
        lambda args: (
            _write_json(  # noqa: ARG005
                tmp_path,
                str(args.output_json),
                {'summary': {'drift_count': 0, 'errors': [], 'status': 'ok'}},
            )
            or 0
        ),
    )
    monkeypatch.setattr(
        module.state_mirror,
        '_run',
        lambda args: (
            _write_json(  # noqa: ARG005
                tmp_path,
                str(args.report_json),
                {'metrics': {'planned_actions': 2, 'failed_actions': 0}},
            )
            or 0
        ),
    )
    captured_cutover_profiles = []

    def _cutover(args):  # noqa: ANN001
        captured_cutover_profiles.append(str(args.profile))
        _write_json(
            tmp_path,
            str(args.output_json),
            {'summary': {'failed_count': 0, 'status': 'pass'}},
        )
        return 0

    monkeypatch.setattr(module.cutover_dry_run, '_run', _cutover)

    args = _args(
        primary_provider='gitlab',
        secondary_provider='youtrack',
        cutover_profile='',
        run_cutover_dry_run=True,
    )
    exit_code = module._run(args)  # noqa: SLF001

    assert exit_code == 0
    assert captured_cutover_profiles == ['agentic-team-gitlab', 'agentic-team-gitlab']
