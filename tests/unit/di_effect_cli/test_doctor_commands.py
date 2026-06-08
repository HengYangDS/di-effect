"""Tests for doctor command wrappers."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from typing import NoReturn

import pytest
from typer.testing import CliRunner

import di_effect_cli.doctor.commands.bootstrap as bootstrap_commands
import di_effect_cli.doctor.extensions.scaffold as scaffold
import di_effect_cli.doctor.runtime.app as doctor_app
from tests._cli_output import plain_output
from tests._doctor_command_fixtures import _host_env_status
from tests._namespace import TestNamespace

# ============================================================================
# Tests
# ============================================================================


def test_config_command_mutually_exclusive() -> None:
    app = doctor_app.build_app()
    result = CliRunner().invoke(
        app,
        ['doctor', 'config', '--surface', 'policy.run', '--env-prefix', 'BAR_'],
    )
    assert result.exit_code != 0
    assert 'mutually exclusive' in plain_output(result.output)


def test_doctor_env_python_ensure_uses_host_env_ensure_helper(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    import di_effect_tooling.repo.host_env.contract as env_contract_module
    import di_effect_tooling.repo.host_env.runtime.reconciliation as env_management_module

    app = doctor_app.build_app()
    status = _host_env_status(tmp_path)
    calls = {'apply_called': False}

    monkeypatch.setattr(
        bootstrap_commands,
        'prepare_cli_args',
        lambda _ctx, **kwargs: TestNamespace(**kwargs),
        raising=False,
    )
    monkeypatch.setattr(
        env_contract_module, 'resolve_repo_root', lambda *_args, **_kwargs: tmp_path
    )

    def _fake_ensure(root: object, manager_override: object = '') -> object:
        calls['root'] = root
        calls['manager_override'] = manager_override
        return status

    def _unexpected_apply(*_args: object, **_kwargs: object) -> NoReturn:
        calls['apply_called'] = True
        raise AssertionError('doctor env python --ensure must call ensure_host_env_python')

    monkeypatch.setattr(env_management_module, 'ensure_host_env_python', _fake_ensure)
    monkeypatch.setattr(env_management_module, 'apply_host_env', _unexpected_apply)

    result = CliRunner().invoke(
        app,
        ['env', 'python', '--repo-root', str(tmp_path), '--host-env-manager', 'pixi', '--ensure'],
    )

    assert result.exit_code == 0
    assert result.output.strip() == '/.pixi/envs/di-effect/bin/python'
    assert calls['root'] == tmp_path
    assert calls['manager_override'] == 'pixi'
    assert calls['apply_called'] is False


def test_doctor_env_workspace_commands_prepare_and_dispatch(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    import di_effect_tooling.repo.host_env.contract as env_contract_module
    import di_effect_tooling.repo.workspace.bootstrap as workspace_bootstrap

    app = doctor_app.build_app()
    calls = {}

    def _fake_prepare_cli_args(ctx_value: object, **kwargs: object) -> object:
        calls['ctx'] = ctx_value
        calls['prepare_kwargs'] = dict(kwargs)
        return TestNamespace(**kwargs)

    def _fake_workspace_command(
        *,
        root: object,
        host_env_manager: object = '',
        work_provider: object = '',
        mcp_profile: object = '',
        ide: object = '',
        dry_run: object = False,
    ) -> object:
        calls.setdefault('workspace_calls', []).append(
            {
                'root': root,
                'host_env_manager': host_env_manager,
                'work_provider': work_provider,
                'mcp_profile': mcp_profile,
                'ide': ide,
                'dry_run': dry_run,
            }
        )
        return 23 + len(calls['workspace_calls'])

    monkeypatch.setattr(
        bootstrap_commands, 'prepare_cli_args', _fake_prepare_cli_args, raising=False
    )
    monkeypatch.setattr(
        env_contract_module, 'resolve_repo_root', lambda *_args, **_kwargs: tmp_path
    )
    monkeypatch.setattr(workspace_bootstrap, 'apply_workspace', _fake_workspace_command)
    monkeypatch.setattr(workspace_bootstrap, 'doctor_workspace', _fake_workspace_command)

    runner = CliRunner()
    apply_result = runner.invoke(
        app,
        [
            'env',
            'apply',
            '--repo-root',
            str(tmp_path),
            '--host-env-manager',
            'pixi',
            '--work-provider',
            'control_plane',
            '--mcp-profile',
            'local',
            '--ide',
            'pycharm',
            '--dry-run',
        ],
    )
    doctor_result = runner.invoke(
        app,
        [
            'env',
            'doctor',
            '--repo-root',
            str(tmp_path),
            '--host-env-manager',
            'pixi',
            '--work-provider',
            'control_plane',
            '--mcp-profile',
            'local',
            '--ide',
            'pycharm',
            '--dry-run',
        ],
    )

    assert apply_result.exit_code == 0
    assert doctor_result.exit_code == 0
    assert calls['prepare_kwargs']['script_path'] == Path(bootstrap_commands.__file__)
    assert calls['workspace_calls'] == [
        {
            'root': tmp_path,
            'host_env_manager': 'pixi',
            'work_provider': 'control_plane',
            'mcp_profile': 'local',
            'ide': 'pycharm',
            'dry_run': True,
        },
        {
            'root': tmp_path,
            'host_env_manager': 'pixi',
            'work_provider': 'control_plane',
            'mcp_profile': 'local',
            'ide': 'pycharm',
            'dry_run': True,
        },
    ]


def test_doctor_env_install_prepares_cli_args_and_defaults_python(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    import di_effect_tooling.repo.host_env.contract as env_contract_module
    import di_effect_tooling.repo.requirements.runtime.installation as requirements_management

    app = doctor_app.build_app()
    calls = {}

    def _fake_prepare_cli_args(ctx_value: object, **kwargs: object) -> object:
        calls['ctx'] = ctx_value
        calls['prepare_kwargs'] = dict(kwargs)
        return TestNamespace(**kwargs)

    def _fake_install_requirements_group(
        *,
        root: object,
        group: object = 'dev',
        python_cmd: object = '',
        installer: object = 'pip',
        require_lock: object = False,
        prefer_txt: object = False,
        upgrade_pip: object = False,
        dry_run: object = False,
    ) -> int:
        calls['install_call'] = {
            'root': root,
            'group': group,
            'python_cmd': python_cmd,
            'installer': installer,
            'require_lock': require_lock,
            'prefer_txt': prefer_txt,
            'upgrade_pip': upgrade_pip,
            'dry_run': dry_run,
        }
        return 29

    monkeypatch.setattr(
        bootstrap_commands, 'prepare_cli_args', _fake_prepare_cli_args, raising=False
    )
    monkeypatch.setattr(
        env_contract_module, 'resolve_repo_root', lambda *_args, **_kwargs: tmp_path
    )
    monkeypatch.setattr(
        requirements_management,
        'install_requirements_group',
        _fake_install_requirements_group,
    )

    result = CliRunner().invoke(
        app,
        [
            'env',
            'install',
            '--repo-root',
            str(tmp_path),
            '--installer',
            'uv-install',
            '--require-lock',
            '--prefer-txt',
            '--upgrade-pip',
            '--dry-run',
        ],
    )

    assert result.exit_code == 0
    assert calls['prepare_kwargs']['script_path'] == Path(bootstrap_commands.__file__)
    assert calls['install_call'] == {
        'root': tmp_path,
        'group': 'dev',
        'python_cmd': sys.executable,
        'installer': 'uv-install',
        'require_lock': True,
        'prefer_txt': True,
        'upgrade_pip': True,
        'dry_run': True,
    }


def test_config_command_template_set_error() -> None:
    app = doctor_app.build_app()
    result = CliRunner().invoke(app, ['doctor', 'config', '--template', '--set', 'foo=1'])
    assert result.exit_code != 0
    assert '--set is not supported' in plain_output(result.output)


def test_config_command_invalid_formats() -> None:
    app = doctor_app.build_app()
    result = CliRunner().invoke(
        app,
        ['doctor', 'config', '--template', '--template-format', 'bad', '--key', 'foo'],
    )
    assert result.exit_code != 0
    assert 'Invalid template format' in plain_output(result.output)

    result = CliRunner().invoke(
        app,
        ['doctor', 'config', '--export', '--export-format', 'bad', '--key', 'foo'],
    )
    assert result.exit_code != 0
    assert 'Invalid export format' in plain_output(result.output)


def test_config_command_template_json_rejects_config_section() -> None:
    app = doctor_app.build_app()
    result = CliRunner().invoke(
        app,
        [
            'doctor',
            'config',
            '--template',
            '--template-format',
            'json',
            '--config-section',
            'policy',
            '--key',
            'foo',
        ],
    )
    assert result.exit_code != 0
    assert 'JSON config template does not support config sections' in plain_output(result.output)


def test_init_requires_action() -> None:
    app = doctor_app.build_app()
    result = CliRunner().invoke(app, ['init'])
    assert result.exit_code != 0
    assert 'Select at least one init action' in plain_output(result.output)


def test_init_invalid_template_format() -> None:
    app = doctor_app.build_app()
    result = CliRunner().invoke(app, ['init', '--template-format', 'bad', '--key', 'foo'])
    assert result.exit_code != 0
    assert 'Invalid template format' in plain_output(result.output)


def test_init_template_json_rejects_config_section() -> None:
    app = doctor_app.build_app()
    result = CliRunner().invoke(
        app,
        [
            'init',
            '--template-format',
            'json',
            '--config-section',
            'policy',
            '--key',
            'foo',
            '--config',
            '-',
        ],
    )
    assert result.exit_code != 0
    assert 'JSON config template does not support config sections' in plain_output(result.output)


def test_init_reserved_plugin_name() -> None:
    app = doctor_app.build_app()
    result = CliRunner().invoke(app, ['init', '--plugin-name', 'doctor'])
    assert result.exit_code != 0
    assert 'reserved' in plain_output(result.output).lower()


def test_init_completions_dry_run(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    app = doctor_app.build_app()
    monkeypatch.setattr(scaffold, 'find_repo_root', lambda _start=None: tmp_path)
    result = CliRunner().invoke(
        app,
        ['init', '--completions', '--dry-run', '--shell', 'zsh'],
    )
    assert result.exit_code == 0
    assert 'Would run:' in plain_output(result.output)


def test_config_command_template_and_export_are_mutually_exclusive() -> None:
    app = doctor_app.build_app()
    result = CliRunner().invoke(
        app,
        ['doctor', 'config', '--template', '--export', '--key', 'foo'],
    )
    assert result.exit_code != 0
    assert 'mutually exclusive' in plain_output(result.output)


def test_config_command_template_rejects_json_and_strict() -> None:
    app = doctor_app.build_app()
    result = CliRunner().invoke(
        app,
        ['doctor', 'config', '--template', '--json', '--key', 'foo'],
    )
    assert result.exit_code != 0
    assert '--json cannot be used with --template' in plain_output(result.output)

    result = CliRunner().invoke(
        app,
        ['doctor', 'config', '--template', '--strict', '--key', 'foo'],
    )
    assert result.exit_code != 0
    assert '--check is not supported with --template' in plain_output(result.output)


def test_config_command_export_rejects_json() -> None:
    app = doctor_app.build_app()
    result = CliRunner().invoke(
        app,
        ['doctor', 'config', '--export', '--json', '--key', 'foo'],
    )
    assert result.exit_code != 0
    assert '--json cannot be used with --export' in plain_output(result.output)


def test_config_command_template_success() -> None:
    app = doctor_app.build_app()
    result = CliRunner().invoke(
        app,
        [
            'doctor',
            'config',
            '--template',
            '--key',
            'alpha',
            '--template-format',
            'toml',
            '--template-output',
            '-',
        ],
    )
    assert result.exit_code == 0
    assert 'Config template generated' in plain_output(result.output)
