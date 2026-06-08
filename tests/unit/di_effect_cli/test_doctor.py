"""Tests for doctor diagnostics helpers."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path

import pytest

import di_effect_cli.doctor.extensions.inspection as plugins
import di_effect_cli.doctor.output.formatters as formatters
import di_effect_cli.doctor.output.writers as output_writers
import di_effect_cli.doctor.runtime.app as doctor_app
import di_effect_cli.doctor.runtime.command_introspection as command_introspection
import di_effect_cli.doctor.runtime.surfaces as surfaces
from di_effect_core.computation.core import Computation
from di_effect_core.injector.config import DIConfig
from di_effect_core.injector.variants.core import Injector
from di_effect_core.markers.injection import Inject
from di_effect_core.registry.scope import Scope
from di_effect_core.result.base import Result
from tests._doctor_plugin_doubles import DummyDistribution
from tests._doctor_plugin_doubles import DummyEntryPoint
from tests._json import load_json_mapping_file
from tests._json import parse_json_mapping_text
from tests._namespace import TestNamespace
from tests._namespace import module_double
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Private Helpers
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


def testformat_diagnostics_snapshot(snapshot: object) -> None:
    injector = _build_injector()
    text = formatters.format_diagnostics(injector.diagnostics())
    snapshot(text + '\n', name='doctor_graph_summary', ext='txt')


def testwrite_output_creates_file(tmp_path: Path) -> None:
    path = tmp_path / 'diag.txt'
    output_writers.write_output(str(path), 'ok')
    assert path.read_text(encoding='utf-8') == 'ok'


def testload_injector_from_factory(monkeypatch: pytest.MonkeyPatch) -> None:
    module = module_double('doctor_test_module')

    def build_injector() -> object:
        return Injector()

    module.build_injector = build_injector
    monkeypatch.setitem(sys.modules, 'doctor_test_module', module)
    injector = command_introspection.load_injector('doctor_test_module:build_injector')
    assert isinstance(injector, Injector)


# ============================================================================
# Tests
# ============================================================================


def test_graph_mermaid_snapshot(snapshot: object) -> None:
    injector = _build_injector()
    snapshot(injector.dependency_graph.to_mermaid() + '\n', name='doctor_graph_mermaid', ext='txt')


def test_doctor_cli_json_output(monkeypatch: pytest.MonkeyPatch) -> None:
    from typer.testing import CliRunner

    monkeypatch.setattr(command_introspection, 'load_injector', lambda _factory: _build_injector())
    app = doctor_app.build_app()
    result = CliRunner().invoke(app, ['doctor', 'graph', '--json'])
    assert result.exit_code == 0
    assert '"registry_version"' in result.output


def test_doctor_edges_summary(monkeypatch: pytest.MonkeyPatch) -> None:
    from typer.testing import CliRunner

    monkeypatch.setattr(command_introspection, 'load_injector', lambda _factory: _build_injector())
    app = doctor_app.build_app()
    result = CliRunner().invoke(app, ['doctor', 'graph', '--edges-summary'])
    assert result.exit_code == 0
    assert 'Edge Summary' in result.output
    assert 'Strong' in result.output
    assert 'Lazy' in result.output


def test_doctor_plan_snapshot(monkeypatch: pytest.MonkeyPatch) -> None:
    from typer.testing import CliRunner

    monkeypatch.setattr(
        command_introspection, 'load_injector', lambda _factory: _build_injector_with_plan()
    )
    app = doctor_app.build_app()
    result = CliRunner().invoke(app, ['doctor', 'plan'])
    assert result.exit_code == 0
    assert 'Plan Cache Snapshot' in result.output
    assert 'Plan ' in result.output


def test_doctor_plan_json(monkeypatch: pytest.MonkeyPatch) -> None:
    from typer.testing import CliRunner

    monkeypatch.setattr(
        command_introspection, 'load_injector', lambda _factory: _build_injector_with_plan()
    )
    app = doctor_app.build_app()
    result = CliRunner().invoke(app, ['doctor', 'plan', '--json'])
    assert result.exit_code == 0
    payload = parse_json_mapping_text(result.output)
    assert payload['schema_version']
    assert payload['plan_cache']['size'] == 1
    assert payload['plans'][0]['plan_id']
    assert payload['plans'][0]['valid'] is True


def test_doctor_graph_json_filters_lazy(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from typer.testing import CliRunner

    monkeypatch.setattr(command_introspection, 'load_injector', lambda _factory: _build_injector())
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


def test_doctor_graph_mermaid_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from typer.testing import CliRunner

    monkeypatch.setattr(command_introspection, 'load_injector', lambda _factory: _build_injector())
    app = doctor_app.build_app()
    mermaid_path = tmp_path / 'graph.mmd'
    result = CliRunner().invoke(app, ['doctor', 'graph', '--graph-mermaid', str(mermaid_path)])
    assert result.exit_code == 0
    assert mermaid_path.exists()


def test_doctor_plugins_json(monkeypatch: pytest.MonkeyPatch) -> None:
    from typer.testing import CliRunner

    from di_effect_tooling.cli.runtime.entrypoint import typer

    def build_plugin() -> object:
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


def test_doctor_plugins_verbose(monkeypatch: pytest.MonkeyPatch) -> None:
    from typer.testing import CliRunner

    from di_effect_tooling.cli.runtime.entrypoint import typer

    entries = [
        DummyEntryPoint(
            'alpha',
            typer.Typer(),
            value='alpha.cli:app',
            dist=DummyDistribution('alpha-dist', '1.2.3'),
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


def test_doctor_plugins_manifest(monkeypatch: pytest.MonkeyPatch) -> None:
    from typer.testing import CliRunner

    from di_effect_tooling.cli.runtime.entrypoint import typer

    app = typer.Typer()
    app.manifest = lambda: TestNamespace(
        name='demo',
        plugin_type='cli',
        capabilities=('doctor.plugins',),
        events=('di.*',),
        schema_version=1,
        version='0.1.0',
    )

    entries = [DummyEntryPoint('alpha', app)]
    monkeypatch.setattr(plugins, '_iter_entry_points', lambda _group: entries)
    cli = doctor_app.build_app()
    result = CliRunner().invoke(cli, ['doctor', 'plugins', '--json', '--verbose'])
    assert result.exit_code == 0
    payload = parse_json_mapping_text(result.output)
    manifest = payload['plugins'][0]['manifest']
    assert manifest['name'] == 'demo'
    assert manifest['version'] == '0.1.0'


def test_doctor_plugins_manifest_invalid(monkeypatch: pytest.MonkeyPatch) -> None:
    from typer.testing import CliRunner

    from di_effect_tooling.cli.runtime.entrypoint import typer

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


def test_doctor_plan_check_and_prune(monkeypatch: pytest.MonkeyPatch) -> None:
    from typer.testing import CliRunner

    injector = _build_injector_with_plan()
    injector.register(Bar, Bar, scope=Scope.SINGLETON)

    monkeypatch.setattr(command_introspection, 'load_injector', lambda _factory: injector)
    app = doctor_app.build_app()

    result = CliRunner().invoke(app, ['doctor', 'plan', '--json', '--check'])
    assert result.exit_code == 1
    payload = parse_json_mapping_text(result.output)
    assert payload['plans'][0]['compatible'] is False

    result = CliRunner().invoke(app, ['doctor', 'plan', '--json', '--prune-strict'])
    assert result.exit_code == 0
    payload = parse_json_mapping_text(result.output)
    assert payload['pruned']['removed'] == 1


def test_doctor_plan_filter_and_import_export(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from typer.testing import CliRunner

    injector = _build_injector_with_plan()
    injector.register(Bar, Bar, scope=Scope.SINGLETON)

    monkeypatch.setattr(command_introspection, 'load_injector', lambda _factory: injector)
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


def test_doctor_plugins_check(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    from typer.testing import CliRunner

    from di_effect_tooling.cli.runtime.entrypoint import typer

    entries = [
        DummyEntryPoint('ok', typer.Typer()),
        DummyEntryPoint('bad', object()),
    ]
    monkeypatch.setattr(plugins, '_iter_entry_points', lambda _group: entries)
    monkeypatch.setenv('DI_EFFECT_EVIDENCE_DIR', str(tmp_path))
    app = doctor_app.build_app()
    result = CliRunner().invoke(app, ['doctor', 'plugins', '--check'])
    assert result.exit_code == 1
    snapshot = tmp_path / plugins.PLUGIN_SNAPSHOT_NAME
    assert snapshot.exists()


def test_doctor_config_precedence(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from typer.testing import CliRunner

    config_path = tmp_path / 'config.toml'
    write_toml_mapping_text_file(config_path, '[policy]\nevidence_dir = "from_file"\n')
    monkeypatch.setenv('DI_EFFECT_RUN_POLICY_EVIDENCE_DIR', 'from_env')
    app = doctor_app.build_app()
    result = CliRunner().invoke(
        app,
        [
            'doctor',
            'config',
            '--surface',
            'policy.run',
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
            '--surface',
            'policy.run',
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


def test_doctor_config_strict(tmp_path: Path) -> None:
    from typer.testing import CliRunner

    config_path = tmp_path / 'config.toml'
    write_toml_mapping_text_file(config_path, '[policy]\nevidence_dir = "from_file"\n')
    app = doctor_app.build_app()
    result = CliRunner().invoke(
        app,
        [
            'doctor',
            'config',
            '--surface',
            'policy.run',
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


def test_doctor_config_template_toml(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from typer.testing import CliRunner

    monkeypatch.setattr(
        surfaces,
        'template_values_from_surface',
        lambda *_args, **_kwargs: {'name': 'world', 'flag': False, 'count': 3},
    )
    cli = doctor_app.build_app()
    result = CliRunner().invoke(cli, ['doctor', 'config', '--template', '--surface', 'policy.run'])
    assert result.exit_code == 0
    assert 'Surface: policy.run' in result.output
    assert 'Env prefix: DI_EFFECT_RUN_POLICY_' in result.output
    assert 'name = "world"' in result.output
    assert 'flag = false' in result.output


def test_doctor_config_template_json(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from typer.testing import CliRunner

    monkeypatch.setattr(
        surfaces,
        'template_values_from_surface',
        lambda *_args, **_kwargs: {'name': 'world', 'count': 3},
    )
    cli = doctor_app.build_app()
    result = CliRunner().invoke(
        cli,
        [
            'doctor',
            'config',
            '--template',
            '--template-format',
            'json',
            '--surface',
            'policy.run',
        ],
    )
    assert result.exit_code == 0
    payload = parse_json_mapping_text(result.output)
    assert payload['_meta']['env_prefix'] == 'DI_EFFECT_RUN_POLICY_'
    assert payload['_meta']['env_map']['name'] == 'DI_EFFECT_RUN_POLICY_NAME'
    assert payload['name'] == 'world'


def test_doctor_config_export_json() -> None:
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
            '--export',
            '--export-format',
            'json',
        ],
    )
    assert result.exit_code == 0
    payload = parse_json_mapping_text(result.output)
    assert payload['evidence_dir'] == 'from_cli'


def test_doctor_config_export_json_rejects_config_section() -> None:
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

    assert result.exit_code != 0
    assert 'JSON config export does not support config sections' in result.output


def test_doctor_config_export_discovers_keys(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from typer.testing import CliRunner

    monkeypatch.setattr(
        surfaces,
        'option_names_from_surface',
        lambda *_args, **_kwargs: ['flag', 'name'],
    )
    cli = doctor_app.build_app()
    result = CliRunner().invoke(
        cli,
        ['doctor', 'config', '--export', '--export-format', 'json', '--surface', 'policy.run'],
    )
    assert result.exit_code == 0
    payload = parse_json_mapping_text(result.output)
    assert 'name' in payload
    assert 'flag' in payload


def test_doctor_init_dry_run(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from typer.testing import CliRunner

    config_path = tmp_path / 'config.toml'
    write_toml_mapping_text_file(config_path, 'existing = true\n')
    monkeypatch.setattr(
        surfaces,
        'template_values_from_surface',
        lambda *_args, **_kwargs: {'name': 'world'},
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
    assert config_path.read_text(encoding='utf-8') == 'existing = true\n'
