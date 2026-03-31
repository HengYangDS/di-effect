"""Tests for scripts.maintenance.manage_youtrack_runtime."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

import pytest

from scripts.maintenance import manage_youtrack_runtime as module

# ============================================================================
# Helpers
# ============================================================================


def _args(**overrides) -> SimpleNamespace:
    base = {
        'action': 'status',
        'compose_file': 'tools/youtrack/docker-compose.youtrack.yml',
        'env_file': '.config/env/tools/.env.tools.local',
        'project_name': 'di-effect-youtrack',
        'build': False,
        'require_ready': True,
        'runtime_timeout': 1.0,
        'target_login': 'admin',
        'display_name': '',
        'user_id': '',
        'password': '',
        'password_env': 'DI_EFFECT_YOUTRACK_ADMIN_PASSWORD',
        'clear_profile_email': True,
        'prune_extra_details': True,
        'timeout_seconds': 8,
        'no_env_file': False,
        'recovery_output_json': 'var/artifacts/work_tracking/youtrack_admin_recovery.json',
        'use_mcp_auth_token_fallback': True,
        'extra_args': (),
    }
    base.update(overrides)
    return SimpleNamespace(**base)


# ============================================================================
# Tests
# ============================================================================


def test_run_start_uses_docker_compose_up_detached(monkeypatch, tmp_path: Path) -> None:
    compose_file = tmp_path / 'tools' / 'youtrack' / 'docker-compose.youtrack.yml'
    compose_file.parent.mkdir(parents=True, exist_ok=True)
    compose_file.write_text('services: {}\n', encoding='utf-8')
    env_file = tmp_path / '.config' / 'env' / 'tools' / '.env.tools.local'
    env_file.parent.mkdir(parents=True, exist_ok=True)
    env_file.write_text('DI_EFFECT_YOUTRACK_URL=http://localhost:8081\n', encoding='utf-8')
    captured = {}

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'resolve_repo_path', lambda *_args: compose_file)
    monkeypatch.setattr(module, 'resolve_tools_env_cli_file', lambda *_args: env_file)

    def _capture(argv, cwd=None, **_kwargs):  # noqa: ANN001
        captured['argv'] = tuple(argv)
        captured['cwd'] = cwd
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr(module, 'run_command', _capture)

    exit_code = module._run(_args(action='start', build=True, extra_args=('--wait',)))

    assert exit_code == 0
    assert captured['cwd'] == tmp_path
    assert captured['argv'] == (
        'docker',
        'compose',
        '--env-file',
        '.config/env/tools/.env.tools.local',
        '--project-name',
        'di-effect-youtrack',
        '-f',
        'tools/youtrack/docker-compose.youtrack.yml',
        'up',
        '-d',
        '--build',
        '--wait',
    )


def test_run_doctor_invokes_provider_check_then_recovery_dry_run(monkeypatch) -> None:
    captured = {}

    def _capture_provider(args):  # noqa: ANN001
        captured['provider'] = args
        return 0

    def _capture_recovery(args):  # noqa: ANN001
        captured['recovery'] = args
        return 0

    monkeypatch.setattr(module.run_work_tracking_provider, '_run', _capture_provider)
    monkeypatch.setattr(module.youtrack_admin_recovery, 'run', _capture_recovery)

    exit_code = module._run(
        _args(
            action='doctor',
            env_file='.config/env/tools/.env.tools.local',
            no_env_file=True,
            runtime_timeout=2.5,
            password_env='CUSTOM_PASSWORD_ENV',
            recovery_output_json='var/artifacts/work_tracking/doctor.json',
        )
    )

    assert exit_code == 0
    assert captured['provider'].provider == 'youtrack'
    assert captured['provider'].require_ready is True
    assert captured['provider'].require_runtime is True
    assert captured['provider'].runtime_timeout == 2.5
    assert captured['provider'].env_file == '.config/env/tools/.env.tools.local'
    assert captured['provider'].no_env_file is True
    assert captured['recovery'].apply is False
    assert captured['recovery'].password_env == 'CUSTOM_PASSWORD_ENV'
    assert captured['recovery'].output_json == 'var/artifacts/work_tracking/doctor.json'


def test_run_recover_invokes_apply_recovery(monkeypatch) -> None:
    captured = {}

    def _capture_provider(args):  # noqa: ANN001
        captured['provider'] = args
        return 0

    def _capture_recovery(args):  # noqa: ANN001
        captured['recovery'] = args
        return 0

    monkeypatch.setattr(module.run_work_tracking_provider, '_run', _capture_provider)
    monkeypatch.setattr(module.youtrack_admin_recovery, 'run', _capture_recovery)

    exit_code = module._run(_args(action='recover', require_ready=False))

    assert exit_code == 0
    assert captured['provider'].require_ready is True
    assert captured['recovery'].apply is True


def test_run_recover_stops_when_provider_gate_fails(monkeypatch) -> None:
    captured = {'recovery_called': False}

    monkeypatch.setattr(module.run_work_tracking_provider, '_run', lambda *_args, **_kwargs: 1)

    def _unexpected_recovery(_args):  # noqa: ANN001
        captured['recovery_called'] = True
        return 0

    monkeypatch.setattr(module.youtrack_admin_recovery, 'run', _unexpected_recovery)

    exit_code = module._run(_args(action='recover'))

    assert exit_code == 1
    assert captured['recovery_called'] is False


def test_run_recover_converts_recovery_parameter_error(monkeypatch) -> None:
    monkeypatch.setattr(module.run_work_tracking_provider, '_run', lambda *_args, **_kwargs: 0)

    def _raise_parameter_error(_args):  # noqa: ANN001
        raise module.youtrack_admin_recovery.ParameterError('target-login must not be empty')

    monkeypatch.setattr(module.youtrack_admin_recovery, 'run', _raise_parameter_error)

    with pytest.raises(module.typer.BadParameter, match='target-login must not be empty'):
        module._run(_args(action='recover'))
