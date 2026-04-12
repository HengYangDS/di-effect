"""Tests for doctor diagnostics helpers."""

# ============================================================================
# Imports
# ============================================================================

import sys
import types

import di_effect_cli.doctor.app as doctor_app
import di_effect_cli.doctor.formatters as formatters
import di_effect_cli.doctor.output_writers as output_writers
import di_effect_cli.doctor.plugins as plugins
import di_effect_cli.doctor.scripts as scripts
from di_effect_core.computation.core import Computation
from di_effect_core.injector.config import DIConfig
from di_effect_core.injector.core import Injector
from di_effect_core.markers.injection import Inject
from di_effect_core.registry.scope import Scope
from di_effect_core.result.base import Result
from tests._json import load_json_mapping_file
from tests._json import parse_json_mapping_text
from tests._json import write_json_mapping_file
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Helpers
# ============================================================================


class Foo:
    pass


class Bar:
    pass


class Baz:
    pass


def _build_injector() -> Injector:
    """Build injector."""
    injector = Injector()
    injector.register(Foo, Foo, scope=Scope.SINGLETON)
    injector.register(Bar, Bar, scope=Scope.SINGLETON)
    injector.register(Baz, Baz, scope=Scope.SINGLETON)
    injector.add_dependency(Bar, Foo)
    injector.add_dependency(Bar, Baz, lazy=True)
    return injector


def _build_injector_with_plan() -> Injector:
    """Build injector with plan."""
    injector = Injector(config=DIConfig(auto_compile=True, compile_threshold=1))
    injector.register(Foo, Foo, scope=Scope.SINGLETON)

    def compute(foo: Inject[Foo]) -> Result[Exception, int]:
        return Result.success(1 if isinstance(foo, Foo) else 0)

    comp = Computation.from_function(compute)
    injector.run(comp)
    injector.run(comp)
    return injector


# ============================================================================
# Tests
# ============================================================================


def testformat_diagnostics_snapshot(snapshot):
    injector = _build_injector()
    text = formatters.format_diagnostics(injector.diagnostics())
    snapshot(text + '\n', name='doctor_graph_summary', ext='txt')


def test_graph_mermaid_snapshot(snapshot):
    injector = _build_injector()
    snapshot(injector.dependency_graph.to_mermaid() + '\n', name='doctor_graph_mermaid', ext='txt')


def testwrite_output_creates_file(tmp_path):
    path = tmp_path / 'diag.txt'
    output_writers.write_output(str(path), 'ok')
    assert path.read_text(encoding='utf-8') == 'ok'


def testload_injector_from_factory(monkeypatch):
    module = types.ModuleType('doctor_test_module')

    def build_injector():
        return Injector()

    module.build_injector = build_injector
    monkeypatch.setitem(sys.modules, 'doctor_test_module', module)
    injector = scripts.load_injector('doctor_test_module:build_injector')
    assert isinstance(injector, Injector)


def test_doctor_cli_json_output(monkeypatch):
    from typer.testing import CliRunner

    monkeypatch.setattr(scripts, 'load_injector', lambda _factory: _build_injector())
    app = doctor_app.build_app()
    result = CliRunner().invoke(app, ['doctor', 'graph', '--json'])
    assert result.exit_code == 0
    assert '"registry_version"' in result.output


def test_doctor_edges_summary(monkeypatch):
    from typer.testing import CliRunner

    monkeypatch.setattr(scripts, 'load_injector', lambda _factory: _build_injector())
    app = doctor_app.build_app()
    result = CliRunner().invoke(app, ['doctor', 'graph', '--edges-summary'])
    assert result.exit_code == 0
    assert 'Edge Summary' in result.output
    assert 'Strong' in result.output
    assert 'Lazy' in result.output


def test_doctor_plan_snapshot(monkeypatch):
    from typer.testing import CliRunner

    monkeypatch.setattr(scripts, 'load_injector', lambda _factory: _build_injector_with_plan())
    app = doctor_app.build_app()
    result = CliRunner().invoke(app, ['doctor', 'plan'])
    assert result.exit_code == 0
    assert 'Plan Cache Snapshot' in result.output
    assert 'Plan ' in result.output


def test_doctor_plan_json(monkeypatch):
    from typer.testing import CliRunner

    monkeypatch.setattr(scripts, 'load_injector', lambda _factory: _build_injector_with_plan())
    app = doctor_app.build_app()
    result = CliRunner().invoke(app, ['doctor', 'plan', '--json'])
    assert result.exit_code == 0
    payload = parse_json_mapping_text(result.output)
    assert payload['schema_version']
    assert payload['plan_cache']['size'] == 1
    assert payload['plans'][0]['plan_id']
    assert payload['plans'][0]['valid'] is True


def test_doctor_graph_json_filters_lazy(tmp_path, monkeypatch):
    from typer.testing import CliRunner

    monkeypatch.setattr(scripts, 'load_injector', lambda _factory: _build_injector())
    app = doctor_app.build_app()

    graph_path = tmp_path / 'graph.json'
    result = CliRunner().invoke(app, ['doctor', 'graph', '--graph-json', str(graph_path)])
    assert result.exit_code == 0
    data = load_json_mapping_file(graph_path)
    assert data['schema_version'] == '1.1'
    assert any(edge['lazy'] for edge in data['edges'])

    strong_path = tmp_path / 'graph_strong.json'
    result = CliRunner().invoke(
        app,
        ['doctor', 'graph', '--graph-json', str(strong_path), '--strong-only'],
    )
    assert result.exit_code == 0
    data = load_json_mapping_file(strong_path)
    assert all(not edge['lazy'] for edge in data['edges'])


def test_doctor_graph_mermaid_file(tmp_path, monkeypatch):
    from typer.testing import CliRunner

    monkeypatch.setattr(scripts, 'load_injector', lambda _factory: _build_injector())
    app = doctor_app.build_app()
    mermaid_path = tmp_path / 'graph.mmd'
    result = CliRunner().invoke(app, ['doctor', 'graph', '--graph-mermaid', str(mermaid_path)])
    assert result.exit_code == 0
    assert mermaid_path.exists()


def test_doctor_plugins_json(monkeypatch):
    from typer.testing import CliRunner

    from di_effect_tooling.cli.runtime import typer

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
    monkeypatch.setattr(plugins, '_iter_entry_points', lambda _group: entries)
    app = doctor_app.build_app()
    result = CliRunner().invoke(app, ['doctor', 'plugins', '--json'])
    assert result.exit_code == 0
    payload = parse_json_mapping_text(result.output)
    statuses = {item['name']: item['status'] for item in payload['plugins']}
    assert statuses['alpha'] == 'loaded'
    assert statuses['beta'] == 'loaded'
    assert statuses['doctor'] == 'reserved'
    assert statuses['invalid'] == 'invalid'
    assert statuses['broken'] == 'error'


def test_doctor_plugins_verbose(monkeypatch):
    from typer.testing import CliRunner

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
    result = CliRunner().invoke(app, ['doctor', 'plugins', '--json', '--verbose'])
    assert result.exit_code == 0
    payload = parse_json_mapping_text(result.output)
    plugin = payload['plugins'][0]
    assert plugin['entrypoint'] == 'alpha.cli:app'
    assert plugin['distribution'] == 'alpha-dist'
    assert plugin['version'] == '1.2.3'


def test_doctor_plugins_manifest(monkeypatch):
    from typer.testing import CliRunner

    from di_effect_tooling.cli.runtime import typer

    class DummyManifest:
        def __init__(self):
            self.name = 'demo'
            self.plugin_type = 'cli'
            self.capabilities = ('doctor.plugins',)
            self.events = ('di.*',)
            self.schema_version = 1
            self.version = '0.1.0'

    class DummyEntryPoint:
        def __init__(self, name, target):
            self.name = name
            self._target = target

        def load(self):
            return self._target

    app = typer.Typer()
    app.manifest = DummyManifest

    entries = [DummyEntryPoint('alpha', app)]
    monkeypatch.setattr(plugins, '_iter_entry_points', lambda _group: entries)
    cli = doctor_app.build_app()
    result = CliRunner().invoke(cli, ['doctor', 'plugins', '--json', '--verbose'])
    assert result.exit_code == 0
    payload = parse_json_mapping_text(result.output)
    manifest = payload['plugins'][0]['manifest']
    assert manifest['name'] == 'demo'
    assert manifest['version'] == '0.1.0'


def test_doctor_plugins_manifest_invalid(monkeypatch):
    from typer.testing import CliRunner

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
    result = CliRunner().invoke(cli, ['doctor', 'plugins', '--json', '--check'])
    assert result.exit_code == 1
    payload = parse_json_mapping_text(result.output)
    plugin = payload['plugins'][0]
    assert plugin['status'] == 'loaded'
    assert plugin['message'] == 'manifest invalid'
    assert plugin['manifest_errors']


def test_doctor_plan_check_and_prune(monkeypatch):
    from typer.testing import CliRunner

    injector = _build_injector_with_plan()
    injector.register(Bar, Bar, scope=Scope.SINGLETON)

    monkeypatch.setattr(scripts, 'load_injector', lambda _factory: injector)
    app = doctor_app.build_app()

    result = CliRunner().invoke(app, ['doctor', 'plan', '--json', '--check'])
    assert result.exit_code == 1
    payload = parse_json_mapping_text(result.output)
    assert payload['plans'][0]['compatible'] is False

    result = CliRunner().invoke(app, ['doctor', 'plan', '--json', '--prune-strict'])
    assert result.exit_code == 0
    payload = parse_json_mapping_text(result.output)
    assert payload['pruned']['removed'] == 1


def test_doctor_plan_filter_and_import_export(tmp_path, monkeypatch):
    from typer.testing import CliRunner

    injector = _build_injector_with_plan()
    injector.register(Bar, Bar, scope=Scope.SINGLETON)

    monkeypatch.setattr(scripts, 'load_injector', lambda _factory: injector)
    app = doctor_app.build_app()

    export_path = tmp_path / 'plan_snapshot.json'
    result = CliRunner().invoke(app, ['doctor', 'plan', '--export', str(export_path), '--json'])
    assert result.exit_code == 0
    exported = load_json_mapping_file(export_path)
    assert exported['plans']

    result = CliRunner().invoke(
        app,
        ['doctor', 'plan', '--import', str(export_path), '--json', '--filter', 'incompatible'],
    )
    assert result.exit_code == 0
    payload = parse_json_mapping_text(result.output)
    assert payload['plans']


def test_doctor_plugins_check(monkeypatch, tmp_path):
    from typer.testing import CliRunner

    from di_effect_tooling.cli.runtime import typer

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
    monkeypatch.setattr(plugins, '_iter_entry_points', lambda _group: entries)
    monkeypatch.setenv('DI_EFFECT_EVIDENCE_DIR', str(tmp_path))
    app = doctor_app.build_app()
    result = CliRunner().invoke(app, ['doctor', 'plugins', '--check'])
    assert result.exit_code == 1
    snapshot = tmp_path / 'cli_plugins.json'
    assert snapshot.exists()


def test_doctor_config_precedence(tmp_path, monkeypatch):
    from typer.testing import CliRunner

    config_path = tmp_path / 'config.json'
    write_json_mapping_file(config_path, {'policy': {'evidence_dir': 'from_file'}}, indent=None)
    monkeypatch.setenv('DI_EFFECT_RUN_POLICY_EVIDENCE_DIR', 'from_env')
    app = doctor_app.build_app()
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
    payload = parse_json_mapping_text(result.output)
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
    payload = parse_json_mapping_text(result.output)
    entry = payload['values']['evidence_dir']
    assert entry['source'] == 'cli'
    assert entry['value'] == 'from_cli'


def test_doctor_config_strict(tmp_path):
    from typer.testing import CliRunner

    config_path = tmp_path / 'config.json'
    write_json_mapping_file(config_path, {'policy': {'evidence_dir': 'from_file'}}, indent=None)
    app = doctor_app.build_app()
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
    payload = parse_json_mapping_text(result.output)
    entry = payload['values']['missing_key']
    assert entry['source'] == 'default'


def test_doctor_config_template_toml(tmp_path, monkeypatch):
    from typer.testing import CliRunner

    from di_effect_tooling.cli.runtime import typer

    app = typer.Typer()

    @app.command()
    def run(name: str = 'world', flag: bool = False, count: int = 3) -> None:
        _ = (name, flag, count)

    script_path = tmp_path / 'dummy_script.py'
    script_path.write_text('app = None', encoding='utf-8')
    monkeypatch.setattr(scripts, 'load_script_app', lambda _path: app)
    cli = doctor_app.build_app()
    result = CliRunner().invoke(
        cli, ['doctor', 'config', '--template', '--script', str(script_path)]
    )
    assert result.exit_code == 0
    assert 'Env prefix: DI_EFFECT_DUMMY_SCRIPT_' in result.output
    assert 'name = "world"' in result.output
    assert 'flag = false' in result.output


def test_doctor_config_template_json(tmp_path, monkeypatch):
    from typer.testing import CliRunner

    from di_effect_tooling.cli.runtime import typer

    app = typer.Typer()

    @app.command()
    def run(name: str = 'world', count: int = 3) -> None:
        _ = (name, count)

    script_path = tmp_path / 'dummy_script.py'
    script_path.write_text('app = None', encoding='utf-8')
    monkeypatch.setattr(scripts, 'load_script_app', lambda _path: app)
    cli = doctor_app.build_app()
    result = CliRunner().invoke(
        cli,
        [
            'doctor',
            'config',
            '--template',
            '--template-format',
            'json',
            '--script',
            str(script_path),
        ],
    )
    assert result.exit_code == 0
    payload = parse_json_mapping_text(result.output)
    assert payload['_meta']['env_prefix'] == 'DI_EFFECT_DUMMY_SCRIPT_'
    assert payload['_meta']['env_map']['name'] == 'DI_EFFECT_DUMMY_SCRIPT_NAME'
    assert payload['name'] == 'world'


def test_doctor_config_export_json():
    from typer.testing import CliRunner

    app = doctor_app.build_app()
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
    payload = parse_json_mapping_text(result.output)
    assert payload['policy']['evidence_dir'] == 'from_cli'


def test_doctor_config_export_discovers_keys(tmp_path, monkeypatch):
    from typer.testing import CliRunner

    from di_effect_tooling.cli.runtime import typer

    app = typer.Typer()

    @app.command()
    def run(name: str = 'world', flag: bool = False) -> None:
        _ = (name, flag)

    script_path = tmp_path / 'dummy_script.py'
    script_path.write_text('app = None', encoding='utf-8')
    monkeypatch.setattr(scripts, 'load_script_app', lambda _path: app)
    cli = doctor_app.build_app()
    result = CliRunner().invoke(
        cli,
        ['doctor', 'config', '--export', '--export-format', 'json', '--script', str(script_path)],
    )
    assert result.exit_code == 0
    payload = parse_json_mapping_text(result.output)
    assert 'name' in payload
    assert 'flag' in payload


def test_doctor_init_dry_run(tmp_path, monkeypatch):
    from typer.testing import CliRunner

    from di_effect_tooling.cli.runtime import typer

    app = typer.Typer()

    @app.command()
    def run(name: str = 'world') -> None:
        _ = name

    script_path = tmp_path / 'dummy_script.py'
    script_path.write_text('app = None', encoding='utf-8')
    config_path = tmp_path / 'config.toml'
    write_toml_mapping_text_file(config_path, 'existing = true\n')
    monkeypatch.setattr(scripts, 'load_script_app', lambda _path: app)
    cli = doctor_app.build_app()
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
    assert config_path.read_text(encoding='utf-8') == 'existing = true\n'
