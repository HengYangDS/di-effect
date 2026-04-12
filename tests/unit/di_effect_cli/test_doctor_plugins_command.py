"""Tests for doctor plugins command output."""

# ============================================================================
# Imports
# ============================================================================

from typer.testing import CliRunner

import di_effect_cli.doctor.app as doctor_app
import di_effect_cli.doctor.plugins as plugins
from tests._json import load_json_mapping_file
from tests._json import parse_json_mapping_text

# ============================================================================
# Tests
# ============================================================================


def test_plugins_command_no_plugins(monkeypatch):
    monkeypatch.setattr(plugins, '_iter_entry_points', lambda _group: [])
    app = doctor_app.build_app()
    result = CliRunner().invoke(app, ['doctor', 'plugins'])
    assert result.exit_code == 0
    assert 'No plugins discovered.' in result.output


def test_plugins_command_strict_no_plugins_writes_snapshot(monkeypatch, tmp_path):
    monkeypatch.setattr(plugins, '_iter_entry_points', lambda _group: [])
    monkeypatch.setenv('DI_EFFECT_EVIDENCE_DIR', str(tmp_path))
    app = doctor_app.build_app()
    result = CliRunner().invoke(app, ['doctor', 'plugins', '--check'])
    assert result.exit_code == 0
    assert 'No plugins discovered.' in result.output
    snapshot = tmp_path / 'cli_plugins.json'
    assert snapshot.exists()
    payload = load_json_mapping_file(snapshot)
    assert payload['plugins'] == []


def test_plugins_command_verbose_output(monkeypatch):
    from di_effect_tooling.cli.runtime import typer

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
    app = doctor_app.build_app()
    result = CliRunner().invoke(app, ['doctor', 'plugins', '--verbose'])
    assert result.exit_code == 0
    assert 'Entrypoint' in result.output
    assert 'alpha.cli:app' in result.output
    assert 'Distribution' in result.output
    assert 'alpha-dist 1.2.3' in result.output


def test_plugins_command_verbose_missing_details(monkeypatch):
    from di_effect_tooling.cli.runtime import typer

    class DummyEntryPoint:
        def __init__(self, name, target):
            self.name = name
            self._target = target

        def load(self):
            return self._target

    entries = [DummyEntryPoint('alpha', typer.Typer())]
    monkeypatch.setattr(plugins, '_iter_entry_points', lambda _group: entries)
    app = doctor_app.build_app()
    result = CliRunner().invoke(app, ['doctor', 'plugins', '--verbose'])
    assert result.exit_code == 0
    assert 'Entrypoint' not in result.output
    assert 'Distribution' not in result.output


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
    app = doctor_app.build_app()
    result = CliRunner().invoke(app, ['doctor', 'plugins', '--check'])
    assert result.exit_code == 1
    assert 'Plugin check failed.' in result.output
    payload = load_json_mapping_file(tmp_path / 'cli_plugins.json')
    assert payload['plugins'][0]['status'] == 'invalid'


def test_plugins_command_manifest_errors(monkeypatch):
    from di_effect_tooling.cli.runtime import typer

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
    cli = doctor_app.build_app()
    result = CliRunner().invoke(cli, ['doctor', 'plugins', '--verbose'])
    assert result.exit_code == 0
    assert 'manifest.' in result.output


def test_plugins_command_json_output(monkeypatch):
    from di_effect_tooling.cli.runtime import typer

    class DummyEntryPoint:
        def __init__(self, name, target):
            self.name = name
            self._target = target

        def load(self):
            return self._target

    entries = [DummyEntryPoint('alpha', typer.Typer())]
    monkeypatch.setattr(plugins, '_iter_entry_points', lambda _group: entries)
    app = doctor_app.build_app()
    result = CliRunner().invoke(app, ['doctor', 'plugins', '--json'])
    assert result.exit_code == 0
    payload = parse_json_mapping_text(result.output)
    assert payload['plugins'][0]['name'] == 'alpha'


def test_plugins_command_json_strict_failure(monkeypatch, tmp_path):
    class DummyEntryPoint:
        def __init__(self, name, target):
            self.name = name
            self._target = target

        def load(self):
            return self._target

    entries = [DummyEntryPoint('bad', object())]
    monkeypatch.setattr(plugins, '_iter_entry_points', lambda _group: entries)
    monkeypatch.setenv('DI_EFFECT_EVIDENCE_DIR', str(tmp_path))
    app = doctor_app.build_app()
    result = CliRunner().invoke(app, ['doctor', 'plugins', '--json', '--check'])
    assert result.exit_code == 1
    payload = parse_json_mapping_text(result.output)
    assert payload['plugins'][0]['status'] == 'invalid'


def test_plugins_command_strict_cache_hit(monkeypatch, tmp_path):
    cache_path = tmp_path / 'cli_plugins.json'
    plugins._save_plugin_cache(cache_path, {'cli_plugins': {'fingerprint': 'abc', 'ok': True}})
    monkeypatch.setenv(plugins.PLUGIN_CACHE_ENV, '1')
    monkeypatch.setenv(plugins.PLUGIN_CACHE_PATH_ENV, str(cache_path))
    monkeypatch.setattr(plugins, 'compute_plugins_fingerprint', lambda: 'abc')
    monkeypatch.setattr(
        plugins,
        'inspect_plugins',
        lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError('inspect called')),
    )
    app = doctor_app.build_app()
    result = CliRunner().invoke(app, ['doctor', 'plugins', '--check'])
    assert result.exit_code == 0
    assert 'CLI plugins cache hit; skipping.' in result.output


def test_plugins_command_updates_cache(monkeypatch, tmp_path):
    from di_effect_tooling.cli.runtime import typer

    class DummyEntryPoint:
        def __init__(self, name, target):
            self.name = name
            self._target = target

        def load(self):
            return self._target

    entries = [DummyEntryPoint('alpha', typer.Typer())]
    cache_path = tmp_path / 'cli_plugins.json'
    monkeypatch.setenv(plugins.PLUGIN_CACHE_ENV, '1')
    monkeypatch.setenv(plugins.PLUGIN_CACHE_PATH_ENV, str(cache_path))
    monkeypatch.setattr(plugins, '_iter_entry_points', lambda _group: entries)
    monkeypatch.setattr(plugins, 'compute_plugins_fingerprint', lambda: 'abc')
    app = doctor_app.build_app()
    result = CliRunner().invoke(app, ['doctor', 'plugins'])
    assert result.exit_code == 0
    loaded = plugins._load_plugin_cache(cache_path)
    assert loaded['cli_plugins']['fingerprint'] == 'abc'
