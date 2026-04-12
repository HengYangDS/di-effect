"""Tests for scripts.checks.check_work_tracking_control_plane_lock."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

import di_effect_tooling.cli.check_reporting as reporting_module
import di_effect_tooling.cli.output as output_module
from scripts.checks import check_work_tracking_control_plane_lock as module

# ============================================================================
# Tests
# ============================================================================


def test_collect_issues_passes_with_default_policy():
    issues, statuses = module._collect_issues()  # noqa: SLF001
    assert issues == []
    assert statuses
    assert 'gitlab' in statuses


def test_run_prepares_cli_args_before_dispatch(monkeypatch):
    calls = {}
    ctx = SimpleNamespace()

    def _fake_prepare_cli_args(ctx_value, **kwargs):
        calls['ctx'] = ctx_value
        calls['prepare_kwargs'] = dict(kwargs)
        return SimpleNamespace(**kwargs)

    def _fake_run(**kwargs):
        calls['run_kwargs'] = dict(kwargs)
        return 19

    monkeypatch.setattr(module, 'prepare_cli_args', _fake_prepare_cli_args)
    monkeypatch.setattr(module, '_run', _fake_run)

    exit_code = module.run(
        ctx=ctx,
        strict_readiness=True,
        env_file='.env.test',
        no_env_file=True,
        output_json='var/report.json',
        use_mcp_auth_token_fallback=False,
        config_path='tooling.toml',
        config_section='scripts.checks.check_work_tracking_control_plane_lock',
        log_json=True,
    )

    assert exit_code == 19
    assert calls['ctx'] is ctx
    assert calls['prepare_kwargs']['script_path'] == Path(module.__file__)
    assert calls['run_kwargs'] == {
        'strict_readiness': True,
        'env_file': '.env.test',
        'no_env_file': True,
        'output_json': 'var/report.json',
        'use_mcp_auth_token_fallback': False,
    }


def test_collect_issues_reports_default_provider_mismatch(monkeypatch):
    monkeypatch.setattr(module, 'WORK_TRACKING_DEFAULT_PROVIDER', 'gitlab')
    issues, _statuses = module._collect_issues()  # noqa: SLF001
    assert any('default provider must equal single master provider' in issue for issue in issues)


def test_collect_issues_reports_non_master_without_violation(monkeypatch):
    def _fake_status(provider, **_kwargs):  # noqa: ANN001
        if provider == 'gitlab':
            return {
                'authoritative_provider': True,
                'control_plane_locked': True,
                'adapter_only': False,
                'violations': [],
            }
        return {
            'authoritative_provider': False,
            'control_plane_locked': False,
            'adapter_only': False,
            'violations': [],
        }

    monkeypatch.setattr(module, 'resolve_control_plane_lock_status', _fake_status)
    issues, _statuses = module._collect_issues()  # noqa: SLF001
    assert any('non-master provider must emit lock violations' in issue for issue in issues)


def test_collect_issues_reports_master_not_ready_in_strict_mode(monkeypatch):
    monkeypatch.setattr(module, 'WORK_TRACKING_ALLOWED_PROVIDERS', ('gitlab', 'youtrack'))
    monkeypatch.setattr(module, 'WORK_TRACKING_DEFAULT_PROVIDER', 'gitlab')
    monkeypatch.setattr(module, 'single_master_provider', lambda: 'gitlab')
    monkeypatch.setattr(
        module,
        'is_adapter_only_provider',
        lambda provider: provider == 'youtrack',
    )

    def _fake_status(provider, **_kwargs):  # noqa: ANN001
        if provider == 'gitlab':
            return {
                'authoritative_provider': True,
                'control_plane_locked': True,
                'adapter_only': False,
                'violations': [],
                'ready': False,
                'missing_env': ['DI_EFFECT_GITLAB_TOKEN'],
            }
        return {
            'authoritative_provider': False,
            'control_plane_locked': False,
            'adapter_only': True,
            'violations': ['provider=youtrack is adapter-only; enable adapter mode explicitly'],
            'ready': True,
            'missing_env': [],
        }

    monkeypatch.setattr(module, 'resolve_control_plane_lock_status', _fake_status)
    issues, _statuses = module._collect_issues(  # noqa: SLF001
        strict_readiness=True,
        environ={'DI_EFFECT_GITLAB_URL': 'https://gitlab.local'},
    )
    assert any(
        'master provider must be ready in strict-readiness mode' in issue for issue in issues
    )


def test_main_writes_json_report(tmp_path, monkeypatch):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_collect_issues', lambda **_kwargs: ([], {'gitlab': {}}))

    exit_code = module._run(  # noqa: SLF001
        strict_readiness=False,
        env_file='.config/env/tools/.env.tools.local',
        no_env_file=False,
        output_json='var/artifacts/work_tracking/control_plane_lock_check.json',
    )
    output = tmp_path / 'var/artifacts/work_tracking/control_plane_lock_check.json'

    assert exit_code == 0
    assert output.is_file()
    content = output.read_text(encoding='utf-8')
    assert '"check": "work_tracking_control_plane_lock"' in content
    assert '"strict_readiness": false' in content


def test_run_emits_notice_for_written_report_and_success_summary(tmp_path, monkeypatch):
    messages = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_collect_issues', lambda **_kwargs: ([], {'gitlab': {}}))
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module._run(  # noqa: SLF001
        strict_readiness=False,
        env_file='.config/env/tools/.env.tools.local',
        no_env_file=False,
        output_json='var/artifacts/work_tracking/control_plane_lock_check.json',
    )

    assert exit_code == 0
    assert messages == [
        'Work-tracking control-plane lock notice: '
        'report written: var/artifacts/work_tracking/control_plane_lock_check.json.',
        'Work-tracking control-plane lock passed: strict_readiness=no.',
    ]


def test_run_strict_readiness_uses_shared_env_loader(tmp_path, monkeypatch):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    captured = {}

    def _fake_load_env(  # noqa: ANN001
        *, root, env_file, no_env_file, use_mcp_auth_token_fallback, source_env=None
    ):
        _ = source_env
        captured['loader'] = {
            'root': root,
            'env_file': env_file,
            'no_env_file': no_env_file,
            'use_mcp_auth_token_fallback': use_mcp_auth_token_fallback,
        }
        return (
            {
                'DI_EFFECT_YOUTRACK_TOKEN': 'token-from-header',
                'DI_EFFECT_YOUTRACK_URL': 'http://localhost:8080',
            },
            {'token_fallback_applied': True, 'url_fallback_applied': True},
        )

    def _fake_collect_issues(*, environ=None, strict_readiness=False):  # noqa: ANN001
        captured['environ'] = dict(environ or {})
        captured['strict_readiness'] = strict_readiness
        return [], {'gitlab': {}, 'youtrack': {}}

    monkeypatch.setattr(module, 'load_work_tracking_env', _fake_load_env)
    monkeypatch.setattr(module, '_collect_issues', _fake_collect_issues)

    exit_code = module._run(  # noqa: SLF001
        strict_readiness=True,
        env_file='.env.test',
        no_env_file=False,
        output_json='',
        use_mcp_auth_token_fallback=True,
    )

    assert exit_code == 0
    assert captured['loader'] == {
        'root': tmp_path,
        'env_file': '.env.test',
        'no_env_file': False,
        'use_mcp_auth_token_fallback': True,
    }
    assert captured['strict_readiness'] is True
    assert captured['environ']['DI_EFFECT_YOUTRACK_TOKEN'] == 'token-from-header'
    assert captured['environ']['DI_EFFECT_YOUTRACK_URL'] == 'http://localhost:8080'


def test_run_emits_failure_report(monkeypatch, tmp_path, capsys):
    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'single_master_provider', lambda: 'gitlab')
    monkeypatch.setattr(
        module,
        '_collect_issues',
        lambda **_kwargs: (
            ['non-master provider must emit lock violations: youtrack'],
            {
                'gitlab': {
                    'authoritative_provider': True,
                    'control_plane_locked': True,
                    'adapter_only': False,
                    'ready': True,
                    'violations': [],
                },
                'youtrack': {
                    'authoritative_provider': False,
                    'control_plane_locked': False,
                    'adapter_only': True,
                    'ready': False,
                    'violations': [],
                },
            },
        ),
    )

    exit_code = module._run(  # noqa: SLF001
        strict_readiness=True,
        env_file='.env.test',
        no_env_file=True,
        output_json='',
    )
    output = capsys.readouterr().out

    assert exit_code == 1
    assert 'Work-Tracking Control-Plane Lock' in output
    assert 'Summary' in output
    assert 'Strict readiness' in output
    assert 'Provider Statuses' in output
    assert 'non-master provider must emit lock violations: youtrack' in output
    assert 'gitlab: authoritative=True' in output
