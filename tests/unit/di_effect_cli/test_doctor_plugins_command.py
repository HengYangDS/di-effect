"""Tests for doctor plugins command output."""

# ============================================================================
# Imports
# ============================================================================

import json

from typer.testing import CliRunner

from di_effect_cli.doctor import app as doctor_app
from di_effect_cli.doctor import plugins

# ============================================================================
# Tests
# ============================================================================


def test_plugins_command_no_plugins(monkeypatch):
    monkeypatch.setattr(plugins, '_iter_entry_points', lambda _group: [])
    app = doctor_app._build_app()
    result = CliRunner().invoke(app, ['doctor', 'plugins'])
    assert result.exit_code == 0
    assert 'No plugins discovered.' in result.output


def test_plugins_command_strict_no_plugins_writes_snapshot(monkeypatch, tmp_path):
    monkeypatch.setattr(plugins, '_iter_entry_points', lambda _group: [])
    monkeypatch.setenv('DI_EFFECT_EVIDENCE_DIR', str(tmp_path))
    app = doctor_app._build_app()
    result = CliRunner().invoke(app, ['doctor', 'plugins', '--check'])
    assert result.exit_code == 0
    assert 'No plugins discovered.' in result.output
    snapshot = tmp_path / 'cli_plugins.json'
    assert snapshot.exists()
    payload = json.loads(snapshot.read_text(encoding='utf-8'))
    assert payload['plugins'] == []


def test_plugins_command_verbose_output(monkeypatch):
    import typer

    class DummyDist:
        def __init__(self, name, version):
            self.name = name
            self.version = version

    class DummyEntryPoint:
        def __init__(self, name, target, value=None, dist=None):
            self.name = name
            self._target = target
            self.value = value
            self.dist = dist

        def load(self):
            return self._target

    entries = [
        DummyEntryPoint(
            'alpha',
            typer.Typer(),
            value='alpha.cli:app',
            dist=DummyDist('alpha-dist', '1.2.3'),
        ),
    ]
    monkeypatch.setattr(plugins, '_iter_entry_points', lambda _group: entries)
    app = doctor_app._build_app()
    result = CliRunner().invoke(app, ['doctor', 'plugins', '--verbose'])
    assert result.exit_code == 0
    assert 'entrypoint: alpha.cli:app' in result.output
    assert 'distribution: alpha-dist 1.2.3' in result.output


def test_plugins_command_verbose_missing_details(monkeypatch):
    import typer

    class DummyEntryPoint:
        def __init__(self, name, target):
            self.name = name
            self._target = target

        def load(self):
            return self._target

    entries = [DummyEntryPoint('alpha', typer.Typer())]
    monkeypatch.setattr(plugins, '_iter_entry_points', lambda _group: entries)
    app = doctor_app._build_app()
    result = CliRunner().invoke(app, ['doctor', 'plugins', '--verbose'])
    assert result.exit_code == 0
    assert 'entrypoint:' not in result.output
    assert 'distribution:' not in result.output


def test_plugins_command_strict_failure(monkeypatch, tmp_path):
    class DummyEntryPoint:
        def __init__(self, name, target):
            self.name = name
            self._target = target

        def load(self):
            return self._target

    entries = [DummyEntryPoint('bad', object())]
    monkeypatch.setattr(plugins, '_iter_entry_points', lambda _group: entries)
    monkeypatch.setenv('DI_EFFECT_EVIDENCE_DIR', str(tmp_path))
    app = doctor_app._build_app()
    result = CliRunner().invoke(app, ['doctor', 'plugins', '--check'])
    assert result.exit_code == 1
    assert 'Plugin check failed.' in result.output
    payload = json.loads((tmp_path / 'cli_plugins.json').read_text(encoding='utf-8'))
    assert payload['plugins'][0]['status'] == 'invalid'


def test_plugins_command_manifest_errors(monkeypatch):
    import typer

    class DummyEntryPoint:
        def __init__(self, name, target):
            self.name = name
            self._target = target

        def load(self):
            return self._target

    app = typer.Typer()
    app.manifest = lambda: {'name': '', 'plugin_type': '', 'schema_version': 'bad', 'events': ['']}
    entries = [DummyEntryPoint('alpha', app)]
    monkeypatch.setattr(plugins, '_iter_entry_points', lambda _group: entries)
    cli = doctor_app._build_app()
    result = CliRunner().invoke(cli, ['doctor', 'plugins', '--verbose'])
    assert result.exit_code == 0
    assert 'manifest.' in result.output
