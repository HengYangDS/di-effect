"""Tests for doctor command wrappers."""

# ============================================================================
# Imports
# ============================================================================

from typer.testing import CliRunner

from di_effect_cli.doctor import app as doctor_app
from di_effect_cli.doctor import scaffold

# ============================================================================
# Tests
# ============================================================================


def test_config_command_mutually_exclusive():
    app = doctor_app._build_app()
    result = CliRunner().invoke(
        app,
        ['doctor', 'config', '--script', 'foo.py', '--env-prefix', 'BAR_'],
    )
    assert result.exit_code != 0
    assert 'mutually exclusive' in result.output


def test_config_command_template_set_error():
    app = doctor_app._build_app()
    result = CliRunner().invoke(app, ['doctor', 'config', '--template', '--set', 'foo=1'])
    assert result.exit_code != 0
    assert '--set is not supported' in result.output


def test_config_command_invalid_formats():
    app = doctor_app._build_app()
    result = CliRunner().invoke(
        app,
        ['doctor', 'config', '--template', '--template-format', 'bad', '--key', 'foo'],
    )
    assert result.exit_code != 0
    assert 'Invalid template format' in result.output

    result = CliRunner().invoke(
        app,
        ['doctor', 'config', '--export', '--export-format', 'bad', '--key', 'foo'],
    )
    assert result.exit_code != 0
    assert 'Invalid export format' in result.output


def test_init_requires_action():
    app = doctor_app._build_app()
    result = CliRunner().invoke(app, ['init'])
    assert result.exit_code != 0
    assert 'Select at least one init action' in result.output


def test_init_invalid_template_format():
    app = doctor_app._build_app()
    result = CliRunner().invoke(app, ['init', '--template-format', 'bad', '--key', 'foo'])
    assert result.exit_code != 0
    assert 'Invalid template format' in result.output


def test_init_reserved_plugin_name():
    app = doctor_app._build_app()
    result = CliRunner().invoke(app, ['init', '--plugin-name', 'doctor'])
    assert result.exit_code != 0
    assert 'reserved' in result.output.lower()


def test_init_completions_dry_run(monkeypatch, tmp_path):
    app = doctor_app._build_app()
    monkeypatch.setattr(scaffold, '_find_repo_root', lambda _start=None: tmp_path)
    result = CliRunner().invoke(
        app,
        ['init', '--completions', '--dry-run', '--shell', 'zsh'],
    )
    assert result.exit_code == 0
    assert 'Would run:' in result.output
