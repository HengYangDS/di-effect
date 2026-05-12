"""Tests for doctor config and init command flows."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import NoReturn

import pytest
from typer.testing import CliRunner

import di_effect_cli.doctor.extensions.scaffold as scaffold
import di_effect_cli.doctor.runtime.app as doctor_app
import di_effect_cli.doctor.runtime.surfaces as surfaces
from di_effect_stdlib.config.loaders.formats.toml import write_toml_mapping
from tests._cli_output import invoke_with_stable_terminal
from tests._cli_output import plain_output
from tests._cli_output import unwrapped_plain_output
from tests.unit.di_effect_cli._doctor import CommandResult
from tests.unit.di_effect_cli._doctor_commands import _clear_test_env

# ============================================================================
# Tests
# ============================================================================


def test_config_command_export_success_and_strict_failure() -> None:
    app = doctor_app.build_app()
    result = CliRunner().invoke(
        app,
        [
            'doctor',
            'config',
            '--export',
            '--key',
            'alpha',
            '--export-format',
            'toml',
            '--export-output',
            '-',
            '--env-prefix',
            'DI_EFFECT_TEST_',
        ],
    )
    assert result.exit_code == 0
    assert 'alpha' in plain_output(result.output)

    result = CliRunner().invoke(
        app,
        [
            'doctor',
            'config',
            '--strict',
            '--key',
            'alpha',
            '--env-prefix',
            'DI_EFFECT_TEST_',
        ],
    )
    assert result.exit_code != 0
    assert 'Config check failed' in plain_output(result.output)


def test_config_command_strict_no_keys(monkeypatch: pytest.MonkeyPatch) -> None:
    _clear_test_env(monkeypatch)
    app = doctor_app.build_app()
    result = CliRunner().invoke(
        app,
        [
            'doctor',
            'config',
            '--strict',
            '--env-prefix',
            'DI_EFFECT_TEST_',
        ],
    )
    assert result.exit_code != 0
    assert 'Config check failed.' in plain_output(result.output)


def test_config_command_strict_success(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv('DI_EFFECT_TEST_ALPHA', 'ok')
    app = doctor_app.build_app()
    result = CliRunner().invoke(
        app,
        [
            'doctor',
            'config',
            '--strict',
            '--key',
            'alpha',
            '--env-prefix',
            'DI_EFFECT_TEST_',
        ],
    )
    assert result.exit_code == 0
    output = plain_output(result.output)
    assert 'Config Resolution' in output
    assert 'alpha' in output
    assert '"ok" (env)' in output


def test_config_command_strict_json_output(monkeypatch: pytest.MonkeyPatch) -> None:
    _clear_test_env(monkeypatch)
    app = doctor_app.build_app()
    result = CliRunner().invoke(
        app,
        [
            'doctor',
            'config',
            '--strict',
            '--json',
            '--env-prefix',
            'DI_EFFECT_TEST_',
        ],
    )
    assert result.exit_code != 0
    assert plain_output(result.output).lstrip().startswith('{')


def test_config_command_template_requires_surface_or_key() -> None:
    app = doctor_app.build_app()
    result = CliRunner().invoke(app, ['doctor', 'config', '--template'])
    assert result.exit_code != 0
    assert 'Template requires --surface or --key.' in plain_output(result.output)


def test_config_command_template_load_error(monkeypatch: pytest.MonkeyPatch) -> None:
    def _raise(*_args: object, **_kwargs: object) -> NoReturn:
        raise ValueError('boom')

    monkeypatch.setattr(surfaces, 'template_values_from_surface', _raise)

    app = doctor_app.build_app()
    result = CliRunner().invoke(app, ['doctor', 'config', '--template', '--surface', 'policy.run'])
    assert result.exit_code != 0
    assert 'boom' in plain_output(result.output)


def test_config_command_template_key_subset(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        surfaces,
        'template_values_from_surface',
        lambda *_args, **_kwargs: {'alpha': 'one', 'beta': 'two'},
    )

    cli = doctor_app.build_app()
    result = CliRunner().invoke(
        cli,
        [
            'doctor',
            'config',
            '--template',
            '--surface',
            'policy.run',
            '--key',
            'alpha',
        ],
    )
    assert result.exit_code == 0
    assert 'alpha = "one"' in plain_output(result.output)
    assert 'beta = "two"' not in plain_output(result.output)


def test_config_command_config_file_error(tmp_path: Path) -> None:
    app = doctor_app.build_app()
    config_path = tmp_path / 'config.txt'
    config_path.write_text('oops', encoding='utf-8')
    result = CliRunner().invoke(
        app,
        [
            'doctor',
            'config',
            '--config',
            str(config_path),
            '--key',
            'alpha',
            '--env-prefix',
            'DI_EFFECT_TEST_',
        ],
    )
    assert result.exit_code != 0
    assert 'Unsupported config file extension' in plain_output(result.output)


def test_config_command_export_surface_error(monkeypatch: pytest.MonkeyPatch) -> None:
    def _raise(*_args: object, **_kwargs: object) -> NoReturn:
        raise ValueError('boom')

    monkeypatch.setattr(surfaces, 'option_names_from_surface', _raise)

    app = doctor_app.build_app()
    result = CliRunner().invoke(
        app,
        [
            'doctor',
            'config',
            '--export',
            '--export-format',
            'json',
            '--surface',
            'policy.run',
        ],
    )
    assert result.exit_code != 0
    assert 'boom' in plain_output(result.output)


def test_init_requires_config_when_no_surface(tmp_path: Path) -> None:
    app = doctor_app.build_app()
    result = CliRunner().invoke(app, ['init', '--key', 'alpha'])
    assert result.exit_code != 0
    assert '--config is required when --surface is not provided.' in plain_output(result.output)


def test_init_existing_config_rejected(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    config_path = tmp_path / 'config.toml'
    write_toml_mapping(config_path, {'alpha': 'x'})
    monkeypatch.setattr(
        surfaces,
        'template_values_from_surface',
        lambda *_args, **_kwargs: {'alpha': 'one'},
    )

    cli = doctor_app.build_app()
    result = CliRunner().invoke(
        cli,
        [
            'init',
            '--surface',
            'policy.run',
            '--config',
            str(config_path),
        ],
    )
    assert result.exit_code != 0
    assert 'Config output already exists' in plain_output(result.output)


def test_init_existing_config_dry_run(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    config_path = tmp_path / 'config.toml'
    write_toml_mapping(config_path, {'alpha': 'x'})
    monkeypatch.setattr(
        surfaces,
        'template_values_from_surface',
        lambda *_args, **_kwargs: {'alpha': 'one'},
    )

    cli = doctor_app.build_app()
    result = CliRunner().invoke(
        cli,
        [
            'init',
            '--surface',
            'policy.run',
            '--config',
            str(config_path),
            '--dry-run',
        ],
    )
    assert result.exit_code == 0
    assert 'Would overwrite existing config' in plain_output(result.output)


def test_init_plugin_dry_run_existing_dir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    plugin_dir = tmp_path / 'plugins'
    plugin_dir.mkdir()
    calls = {}

    def _fake_scaffold(path: object, name: object, *, force: object, dry_run: object) -> object:
        calls['path'] = path
        calls['name'] = name
        calls['force'] = force
        calls['dry_run'] = dry_run
        return [path / 'pyproject.toml']

    monkeypatch.setattr(scaffold, 'scaffold_plugin', _fake_scaffold)
    cli = doctor_app.build_app()
    result = CliRunner().invoke(
        cli,
        [
            'init',
            '--plugin-name',
            'demo',
            '--plugin-dir',
            str(plugin_dir),
            '--dry-run',
        ],
    )
    assert result.exit_code == 0
    assert 'Would overwrite existing plugin directory' in plain_output(result.output)
    assert calls['force'] is True
    assert calls['dry_run'] is True


def test_init_completions_repo_root_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(scaffold, 'find_repo_root', lambda _start=None: None)
    cli = doctor_app.build_app()
    result = CliRunner().invoke(cli, ['init', '--completions'])
    assert result.exit_code != 0
    assert 'Repo root not found' in plain_output(result.output)


def test_init_completions_subprocess_failure(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(scaffold, 'find_repo_root', lambda _start=None: tmp_path)
    monkeypatch.setattr(
        'di_effect_cli.doctor.commands.init_command.subprocess.run',
        lambda *_args, **_kwargs: CommandResult(5),
    )
    cli = doctor_app.build_app()
    result = CliRunner().invoke(cli, ['init', '--completions'])
    assert result.exit_code == 5


def test_init_surface_load_error(monkeypatch: pytest.MonkeyPatch) -> None:
    def _raise(*_args: object, **_kwargs: object) -> NoReturn:
        raise ValueError('boom')

    monkeypatch.setattr(surfaces, 'template_values_from_surface', _raise)

    app = doctor_app.build_app()
    result = CliRunner().invoke(app, ['init', '--surface', 'policy.run', '--config', '-'])
    assert result.exit_code != 0
    assert 'boom' in plain_output(result.output)


def test_init_template_requires_surface_or_key(tmp_path: Path) -> None:
    config_path = tmp_path / 'config.toml'
    app = doctor_app.build_app()
    result = CliRunner().invoke(app, ['init', '--config', str(config_path)])
    assert result.exit_code != 0
    assert 'Template requires --surface or --key.' in plain_output(result.output)


def test_init_template_key_subset(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        surfaces,
        'template_values_from_surface',
        lambda *_args, **_kwargs: {'alpha': 'one', 'beta': 'two'},
    )

    cli = doctor_app.build_app()
    result = CliRunner().invoke(
        cli,
        [
            'init',
            '--surface',
            'policy.run',
            '--config',
            '-',
            '--key',
            'alpha',
            '--dry-run',
        ],
    )
    assert result.exit_code == 0
    assert 'alpha = "one"' in plain_output(result.output)
    assert 'beta = "two"' not in plain_output(result.output)


def test_init_default_output_path_dry_run(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        surfaces,
        'template_values_from_surface',
        lambda *_args, **_kwargs: {'alpha': 'one'},
    )
    monkeypatch.chdir(tmp_path)

    cli = doctor_app.build_app()
    result = invoke_with_stable_terminal(
        CliRunner(),
        cli,
        ['init', '--surface', 'policy.run', '--dry-run'],
    )
    assert result.exit_code == 0
    output = unwrapped_plain_output(result.output)
    assert 'Init Preview' in output
    assert 'Planned' in output
    assert 'policy.toml' in output


def test_init_writes_config_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    output_path = tmp_path / 'config.toml'
    monkeypatch.setattr(
        surfaces,
        'template_values_from_surface',
        lambda *_args, **_kwargs: {'alpha': 'one'},
    )

    cli = doctor_app.build_app()
    result = CliRunner().invoke(
        cli,
        ['init', '--surface', 'policy.run', '--config', str(output_path)],
    )
    assert result.exit_code == 0
    assert output_path.exists()
    assert 'Init Results' in plain_output(result.output)
    assert 'Created' in plain_output(result.output)


def test_init_writes_config_to_stdout(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        surfaces,
        'template_values_from_surface',
        lambda *_args, **_kwargs: {'alpha': 'one'},
    )

    cli = doctor_app.build_app()
    result = CliRunner().invoke(
        cli,
        ['init', '--surface', 'policy.run', '--config', '-'],
    )
    assert result.exit_code == 0
    assert 'Config template generated' in plain_output(result.output)


def test_init_plugin_creates_files(tmp_path: Path) -> None:
    plugin_dir = tmp_path / 'plugin'
    app = doctor_app.build_app()
    result = CliRunner().invoke(
        app,
        ['init', '--plugin-name', 'demo', '--plugin-dir', str(plugin_dir)],
    )
    assert result.exit_code == 0
    assert (plugin_dir / 'pyproject.toml').exists()
    assert 'Init Results' in plain_output(result.output)
    assert 'Created' in plain_output(result.output)
