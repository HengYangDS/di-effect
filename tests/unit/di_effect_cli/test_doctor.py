"""Tests for doctor diagnostics helpers."""

import json
import sys
import types

from di_effect_cli import doctor as doctor_module
from di_effect_core.injector import Injector
from di_effect_core.registry import Scope


class Foo:
    pass


class Bar:
    pass


def _build_injector() -> Injector:
    injector = Injector()
    injector.register(Foo, lambda: Foo(), scope=Scope.SINGLETON)
    injector.register(Bar, lambda: Bar(), scope=Scope.SINGLETON)
    injector.add_dependency(Bar, Foo)
    return injector


def test_format_diagnostics_snapshot(snapshot):
    injector = _build_injector()
    text = doctor_module._format_diagnostics(injector.diagnostics())
    snapshot(text + '\n', name='doctor_graph_summary', ext='txt')


def test_graph_mermaid_snapshot(snapshot):
    injector = _build_injector()
    snapshot(injector.dependency_graph.to_mermaid() + '\n', name='doctor_graph_mermaid', ext='txt')


def test_write_output_creates_file(tmp_path):
    path = tmp_path / 'diag.txt'
    doctor_module._write_output(str(path), 'ok')
    assert path.read_text(encoding='utf-8') == 'ok'


def test_load_injector_from_factory(monkeypatch):
    module = types.ModuleType('doctor_test_module')

    def build_injector():
        return Injector()

    module.build_injector = build_injector
    monkeypatch.setitem(sys.modules, 'doctor_test_module', module)
    injector = doctor_module._load_injector('doctor_test_module:build_injector')
    assert isinstance(injector, Injector)


def test_doctor_cli_json_output(monkeypatch):
    from typer.testing import CliRunner

    monkeypatch.setattr(doctor_module, '_load_injector', lambda _factory: _build_injector())
    app = doctor_module._build_app()
    result = CliRunner().invoke(app, ['doctor', 'graph', '--json'])
    assert result.exit_code == 0
    assert '"registry_version"' in result.output


def test_doctor_plugins_json(monkeypatch):
    from typer.testing import CliRunner
    import typer

    class DummyEntryPoint:
        def __init__(self, name, target, value=None, dist=None):
            self.name = name
            self._target = target
            self.value = value
            self.dist = dist

        def load(self):
            if isinstance(self._target, Exception):
                raise self._target
            return self._target

    def build_plugin():
        return typer.Typer()

    entries = [
        DummyEntryPoint('alpha', typer.Typer()),
        DummyEntryPoint('beta', build_plugin),
        DummyEntryPoint('doctor', typer.Typer()),
        DummyEntryPoint('invalid', object()),
        DummyEntryPoint('broken', RuntimeError('boom')),
    ]
    monkeypatch.setattr(doctor_module, '_iter_entry_points', lambda _group: entries)
    app = doctor_module._build_app()
    result = CliRunner().invoke(app, ['doctor', 'plugins', '--json'])
    assert result.exit_code == 0
    payload = json.loads(result.output)
    statuses = {item['name']: item['status'] for item in payload['plugins']}
    assert statuses['alpha'] == 'loaded'
    assert statuses['beta'] == 'loaded'
    assert statuses['doctor'] == 'reserved'
    assert statuses['invalid'] == 'invalid'
    assert statuses['broken'] == 'error'


def test_doctor_plugins_verbose(monkeypatch):
    from typer.testing import CliRunner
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
    monkeypatch.setattr(doctor_module, '_iter_entry_points', lambda _group: entries)
    app = doctor_module._build_app()
    result = CliRunner().invoke(app, ['doctor', 'plugins', '--json', '--verbose'])
    assert result.exit_code == 0
    payload = json.loads(result.output)
    plugin = payload['plugins'][0]
    assert plugin['entrypoint'] == 'alpha.cli:app'
    assert plugin['distribution'] == 'alpha-dist'
    assert plugin['version'] == '1.2.3'


def test_doctor_plugins_check(monkeypatch, tmp_path):
    from typer.testing import CliRunner
    import typer

    class DummyEntryPoint:
        def __init__(self, name, target, value=None, dist=None):
            self.name = name
            self._target = target
            self.value = value
            self.dist = dist

        def load(self):
            if isinstance(self._target, Exception):
                raise self._target
            return self._target

    entries = [
        DummyEntryPoint('ok', typer.Typer()),
        DummyEntryPoint('bad', object()),
    ]
    monkeypatch.setattr(doctor_module, '_iter_entry_points', lambda _group: entries)
    monkeypatch.setenv('DI_EFFECT_EVIDENCE_DIR', str(tmp_path))
    app = doctor_module._build_app()
    result = CliRunner().invoke(app, ['doctor', 'plugins', '--check'])
    assert result.exit_code == 1
    snapshot = tmp_path / 'cli_plugins.json'
    assert snapshot.exists()


def test_doctor_config_precedence(tmp_path, monkeypatch):
    from typer.testing import CliRunner

    config_path = tmp_path / 'config.json'
    config_path.write_text(
        json.dumps({'policy': {'evidence_dir': 'from_file'}}),
        encoding='utf-8',
    )
    monkeypatch.setenv('DI_EFFECT_RUN_POLICY_EVIDENCE_DIR', 'from_env')
    app = doctor_module._build_app()
    result = CliRunner().invoke(
        app,
        [
            'doctor',
            'config',
            '--script',
            'scripts/run/run_policy.py',
            '--config',
            str(config_path),
            '--config-section',
            'policy',
            '--key',
            'evidence_dir',
            '--json',
        ],
    )
    assert result.exit_code == 0
    payload = json.loads(result.output)
    entry = payload['values']['evidence_dir']
    assert entry['source'] == 'env'
    assert entry['value'] == 'from_env'

    result = CliRunner().invoke(
        app,
        [
            'doctor',
            'config',
            '--script',
            'scripts/run/run_policy.py',
            '--config',
            str(config_path),
            '--config-section',
            'policy',
            '--key',
            'evidence_dir',
            '--set',
            'evidence_dir=from_cli',
            '--json',
        ],
    )
    assert result.exit_code == 0
    payload = json.loads(result.output)
    entry = payload['values']['evidence_dir']
    assert entry['source'] == 'cli'
    assert entry['value'] == 'from_cli'


def test_doctor_config_strict(tmp_path):
    from typer.testing import CliRunner

    config_path = tmp_path / 'config.json'
    config_path.write_text(
        json.dumps({'policy': {'evidence_dir': 'from_file'}}),
        encoding='utf-8',
    )
    app = doctor_module._build_app()
    result = CliRunner().invoke(
        app,
        [
            'doctor',
            'config',
            '--script',
            'scripts/run/run_policy.py',
            '--config',
            str(config_path),
            '--config-section',
            'policy',
            '--key',
            'missing_key',
            '--json',
            '--check',
        ],
    )
    assert result.exit_code == 1
    payload = json.loads(result.output)
    entry = payload['values']['missing_key']
    assert entry['source'] == 'default'


def test_doctor_config_template_toml(tmp_path, monkeypatch):
    from typer.testing import CliRunner
    import typer

    app = typer.Typer()

    @app.command()
    def run(name: str = 'world', flag: bool = False, count: int = 3) -> None:
        _ = (name, flag, count)

    script_path = tmp_path / 'dummy_script.py'
    script_path.write_text('app = None', encoding='utf-8')
    monkeypatch.setattr(doctor_module, '_load_script_app', lambda _path: app)
    cli = doctor_module._build_app()
    result = CliRunner().invoke(cli, ['doctor', 'config', '--template', '--script', str(script_path)])
    assert result.exit_code == 0
    assert 'Env prefix: DI_EFFECT_DUMMY_SCRIPT_' in result.output
    assert 'name = \"world\"' in result.output
    assert 'flag = false' in result.output


def test_doctor_config_export_json():
    from typer.testing import CliRunner

    app = doctor_module._build_app()
    result = CliRunner().invoke(
        app,
        [
            'doctor',
            'config',
            '--key',
            'evidence_dir',
            '--set',
            'evidence_dir=from_cli',
            '--config-section',
            'policy',
            '--export',
            '--export-format',
            'json',
        ],
    )
    assert result.exit_code == 0
    payload = json.loads(result.output)
    assert payload['policy']['evidence_dir'] == 'from_cli'


def test_doctor_init_dry_run(tmp_path, monkeypatch):
    from typer.testing import CliRunner
    import typer

    app = typer.Typer()

    @app.command()
    def run(name: str = 'world') -> None:
        _ = name

    script_path = tmp_path / 'dummy_script.py'
    script_path.write_text('app = None', encoding='utf-8')
    config_path = tmp_path / 'config.toml'
    monkeypatch.setattr(doctor_module, '_load_script_app', lambda _path: app)
    cli = doctor_module._build_app()
    result = CliRunner().invoke(
        cli,
        [
            'init',
            '--script',
            str(script_path),
            '--config',
            str(config_path),
            '--dry-run',
        ],
    )
    assert result.exit_code == 0
    assert not config_path.exists()
