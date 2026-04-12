"""Tests for resource command helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from typer.testing import CliRunner

import di_effect_cli.resources as resources_module
import di_effect_cli.resources.commands as resources_commands
from di_effect_stdlib.resources.resolver import ResolvedResource
from tests._json import parse_json_mapping_text

# ============================================================================
# Helpers
# ============================================================================


def _row_lookup(section: dict) -> dict:
    return {str(item['label']): item['value'] for item in section.get('rows', [])}


# ============================================================================
# Tests
# ============================================================================


def test_resolve_config_defaults():
    config = resources_commands._resolve_config(
        packs_root=None,
        registry=None,
        roots=None,
        strict=False,
        verify=True,
    )
    assert config.packs_root is None
    assert config.registry_path is None
    assert config.roots == ()
    assert config.strict is False
    assert config.verify is True


def test_resolve_path_handles_none():
    assert resources_commands._resolve_path(None) is None
    assert resources_commands._resolve_path('') is None


def test_resolve_path_handles_oserror(monkeypatch, tmp_path):
    def _raise(self, *args, **kwargs):
        raise OSError('boom')

    monkeypatch.setattr(Path, 'resolve', _raise, raising=True)
    value = str(tmp_path / 'alpha')
    path = resources_commands._resolve_path(value)
    assert path == Path(value).expanduser()


def test_resolve_paths_filters_empty(tmp_path):
    values = [str(tmp_path / 'one'), '', str(tmp_path / 'two')]
    paths = resources_commands._resolve_paths(values)
    assert [path.name for path in paths] == ['one', 'two']


def test_serialize_resolved():
    resolved = ResolvedResource(
        value='foo',
        path=Path('alpha'),
        source='absolute',
        uri=None,
        cid='sha256:123',
        pack='pack',
        type='sql',
        version='1.0',
        dialect='postgres',
    )
    payload = resources_commands._serialize_resolved(resolved)
    assert payload['value'] == 'foo'
    assert payload['path'] == 'alpha'
    assert payload['source'] == 'absolute'
    assert payload['uri'] is None
    assert payload['cid'] == 'sha256:123'


def test_resources_command_resolve_path(tmp_path, monkeypatch):
    from di_effect_tooling.cli.runtime import typer

    captured = {}

    def fake_emit_report(*values, **kwargs):
        captured['values'] = values
        captured['kwargs'] = kwargs

    monkeypatch.setattr(resources_commands, 'emit_report', fake_emit_report)
    app = typer.Typer()
    resources_commands.register_resources_command(app, typer)
    target = tmp_path / 'data.txt'
    target.write_text('ok', encoding='utf-8')

    result = CliRunner().invoke(app, ['resources', 'resolve', str(target)])
    assert result.exit_code == 0
    assert 'Resolved Resource' in captured['values'][0]
    assert str(target) in captured['values'][0]
    assert 'absolute' in captured['values'][0]
    assert captured['kwargs']['report_type'] == 'resolved_resource'
    assert captured['kwargs']['report_title'] == 'Resolved Resource'
    sections = captured['kwargs']['report_sections']
    assert [section['title'] for section in sections] == ['Summary']
    rows = _row_lookup(sections[0])
    assert rows['Input'] == str(target)
    assert rows['Path'] == str(target)
    assert rows['Source'] == 'absolute'


def test_resources_command_resolve_json(tmp_path, monkeypatch):
    from di_effect_tooling.cli.runtime import typer

    captured = {}

    def fake_emit_line(*values, **kwargs):
        captured['values'] = values
        captured['kwargs'] = kwargs

    monkeypatch.setattr(resources_commands, 'emit_line', fake_emit_line)
    app = typer.Typer()
    resources_commands.register_resources_command(app, typer)
    target = tmp_path / 'data.txt'
    target.write_text('ok', encoding='utf-8')

    result = CliRunner().invoke(app, ['resources', 'resolve', str(target), '--json'])
    assert result.exit_code == 0
    payload = parse_json_mapping_text(captured['values'][0])
    assert payload['value'] == str(target)
    assert payload['path'] == str(target)
    assert payload['source'] == 'absolute'
    assert 'stream' in captured['kwargs']
    assert hasattr(captured['kwargs']['stream'], 'write')


def test_resources_command_builds_config(tmp_path, monkeypatch):
    from di_effect_tooling.cli.runtime import typer

    captured = {}

    class StubResolver:
        def __init__(self, config):
            captured['config'] = config

        def resolve(self, value, resource_type=None):
            captured['value'] = value
            captured['type'] = resource_type
            return ResolvedResource(
                value=value,
                path=tmp_path / 'resolved.txt',
                source='absolute',
            )

    def fake_emit_report(*values, **kwargs):
        captured['emit'] = values
        captured['emit_kwargs'] = kwargs

    monkeypatch.setattr(resources_commands, 'ResourceResolver', StubResolver)
    monkeypatch.setattr(resources_commands, 'emit_report', fake_emit_report)

    app = typer.Typer()
    resources_commands.register_resources_command(app, typer)
    registry = tmp_path / 'registry.json'
    packs_root = tmp_path / 'packs'
    root_one = tmp_path / 'root1'
    root_two = tmp_path / 'root2'

    result = CliRunner().invoke(
        app,
        [
            'resources',
            'resolve',
            'alpha',
            '--type',
            'sql',
            '--registry',
            str(registry),
            '--packs-root',
            str(packs_root),
            '--root',
            str(root_one),
            '--root',
            str(root_two),
            '--strict',
            '--no-verify',
        ],
    )
    assert result.exit_code == 0
    config = captured['config']
    assert config.packs_root == packs_root.resolve()
    assert config.registry_path == registry.resolve()
    assert config.roots == (root_one.resolve(), root_two.resolve())
    assert config.strict is True
    assert config.verify is False
    assert captured['value'] == 'alpha'
    assert captured['type'] == 'sql'
    assert 'Resolved Resource' in captured['emit'][0]
    assert str(tmp_path / 'resolved.txt') in captured['emit'][0]
    assert captured['emit_kwargs']['report_type'] == 'resolved_resource'
    assert captured['emit_kwargs']['report_title'] == 'Resolved Resource'
    sections = captured['emit_kwargs']['report_sections']
    assert [section['title'] for section in sections] == ['Summary']
    rows = _row_lookup(sections[0])
    assert rows['Input'] == 'alpha'
    assert rows['Path'] == str((tmp_path / 'resolved.txt').resolve())
    assert rows['Source'] == 'absolute'


def test_resources_package_boundary_has_no_registration_helper():
    assert hasattr(resources_module, 'register_resources_command') is False
