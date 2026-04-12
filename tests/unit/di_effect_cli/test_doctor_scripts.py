"""Tests for doctor script helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib
import re
import sys
import types
from pathlib import Path

import pytest

import di_effect_cli.doctor.__main__ as doctor_main_module
import di_effect_cli.doctor.app as doctor_app
import di_effect_cli.doctor.scripts as scripts
from di_effect_core.injector.core import Injector
from di_effect_tooling.cli.runtime import click
from di_effect_tooling.cli.runtime import typer

# ============================================================================
# Helpers
# ============================================================================


def _write_script(path: Path, content: str) -> None:
    """Write script."""
    path.write_text(content, encoding='utf-8')


# ============================================================================
# Tests
# ============================================================================


def test_doctor_main_invokes_app(monkeypatch):
    calls = {}

    def _run() -> None:
        calls['called'] = True

    monkeypatch.setattr(doctor_main_module, 'build_app', lambda: _run)
    assert doctor_main_module.main() == 0
    assert calls['called'] is True


def test_module_name_from_path_slug(tmp_path):
    script_path = tmp_path / 'Some Dir' / 'Script Name.py'
    script_path.parent.mkdir(parents=True, exist_ok=True)
    _write_script(script_path, 'class Demo:\n    pass\n\napp = Demo()\n')
    app = scripts.load_script_app(script_path)
    module_name = app.__class__.__module__
    assert module_name.startswith('cli_')
    assert re.fullmatch(r'cli_[a-z0-9_]+', module_name) is not None


def test_load_injector_invalid_format():
    with pytest.raises(ValueError):
        scripts.load_injector('invalid')


def test_load_injector_default():
    injector = scripts.load_injector(None)
    assert isinstance(injector, Injector)


def test_load_injector_requires_callable(monkeypatch):
    module = types.ModuleType('doctor_factory_module')
    module.build = object()
    monkeypatch.setitem(sys.modules, 'doctor_factory_module', module)
    with pytest.raises(TypeError):
        scripts.load_injector('doctor_factory_module:build')


def test_load_injector_requires_injector_return(monkeypatch):
    module = types.ModuleType('doctor_factory_module_return')

    def build():
        return object()

    module.build = build
    monkeypatch.setitem(sys.modules, 'doctor_factory_module_return', module)
    with pytest.raises(TypeError):
        scripts.load_injector('doctor_factory_module_return:build')


def test_load_script_app_missing_path(tmp_path):
    with pytest.raises(ValueError, match='Script not found'):
        scripts.load_script_app(tmp_path / 'missing.py')


def test_load_script_app_invalid_spec(tmp_path, monkeypatch):
    script_path = tmp_path / 'bad_spec.py'
    _write_script(script_path, 'app = None\n')

    class DummySpec:
        loader = None

    monkeypatch.setattr(importlib.util, 'spec_from_file_location', lambda *_a, **_k: DummySpec())
    with pytest.raises(ValueError, match='Unable to load script'):
        scripts.load_script_app(script_path)


def test_load_script_app_doctor_path(monkeypatch, tmp_path):
    doctor_path = tmp_path / 'di_effect_cli' / 'doctor.py'
    doctor_path.parent.mkdir(parents=True, exist_ok=True)
    _write_script(doctor_path, '# doctor stub\n')
    sentinel = object()
    monkeypatch.setattr(doctor_app, 'build_app', lambda: sentinel)
    assert scripts.load_script_app(doctor_path) is sentinel


def test_load_script_app_requires_app(tmp_path):
    script_path = tmp_path / 'no_app.py'
    _write_script(script_path, 'value = 1\n')
    with pytest.raises(ValueError, match='Typer app'):
        scripts.load_script_app(script_path)


def test_load_script_app_returns_app(tmp_path):
    script_path = tmp_path / 'has_app.py'
    _write_script(script_path, 'class Demo:\n    pass\n\napp = Demo()\n')
    app = scripts.load_script_app(script_path)
    assert app.__class__.__name__ == 'Demo'


def test_load_script_app_supports_dataclass_annotations(tmp_path):
    pytest.importorskip('dataclasses')
    script_path = tmp_path / 'dataclass_app.py'
    _write_script(
        script_path,
        (
            'from dataclasses import dataclass\n'
            '\n'
            '@dataclass(frozen=True)\n'
            'class Demo:\n'
            '    value: str\n'
            '\n'
            'app = Demo("ok")\n'
        ),
    )
    app = scripts.load_script_app(script_path)
    assert app.value == 'ok'


def test_select_command_handles_groups():
    app = typer.Typer()

    @app.command()
    def first() -> None:
        return None

    @app.command()
    def second() -> None:
        return None

    with pytest.raises(ValueError, match='Multiple commands'):
        scripts.select_command(app, None)
    with pytest.raises(ValueError, match='Unknown command'):
        scripts.select_command(app, 'missing')
    selected = scripts.select_command(app, 'first')
    assert selected.name == 'first'


def test_select_command_single_command_default():
    app = typer.Typer()

    @app.command()
    def only() -> None:
        return None

    selected = scripts.select_command(app, None)
    assert selected.name == 'only'


def test_select_command_group_single(monkeypatch):
    group = click.Group()

    @group.command()
    def only() -> None:
        return None

    monkeypatch.setattr('typer.main.get_command', lambda _app: group)
    selected = scripts.select_command(object(), None)
    assert selected.name == 'only'


def test_select_command_returns_command(monkeypatch):
    command = click.Command('solo')
    monkeypatch.setattr('typer.main.get_command', lambda _app: command)
    selected = scripts.select_command(object(), None)
    assert selected is command


def test_template_values_from_command_variants():
    options = [
        click.Option(['--tags'], multiple=True, default=('a', 'b')),
        click.Option(['--empty'], multiple=True, default=()),
        click.Option(['--name'], default='alice'),
        click.Option(['--flag'], type=click.BOOL),
        click.Option(['--count'], type=click.INT),
        click.Option(['--ratio'], type=click.FLOAT),
        click.Option(['--other']),
    ]
    command = types.SimpleNamespace(params=options)
    values = scripts.template_values_from_command(command, ignore_keys=[])
    assert values['tags'] == ['a', 'b']
    assert values['empty'] == []
    assert values['name'] == 'alice'
    assert values['flag'] is False
    assert values['count'] == 0
    assert values['ratio'] == 0.0
    assert values['other'] == ''


def test_template_values_from_command_multiple_none_default():
    option = click.Option(['--items'], multiple=True, default=None)
    command = types.SimpleNamespace(params=[option])
    values = scripts.template_values_from_command(command, ignore_keys=[])
    assert values['items'] == []


def test_template_values_from_command_unset_sentinel_defaults():
    class Sentinel:
        name = 'UNSET'

        def __repr__(self) -> str:
            return 'Sentinel.UNSET'

    class ReprOnly:
        def __repr__(self) -> str:
            return 'Sentinel.UNSET'

    options = [
        click.Option(['--flag'], type=click.BOOL, default=Sentinel()),
        click.Option(['--count'], type=click.INT, default=ReprOnly()),
    ]
    command = types.SimpleNamespace(params=options)
    values = scripts.template_values_from_command(command, ignore_keys=[])
    assert values['flag'] is False
    assert values['count'] == 0


def test_template_values_and_option_names():
    opt_name = click.Option(['--name'], default='alice')
    opt_skip = click.Option(['--skip'], default='ignored')
    command = types.SimpleNamespace(params=[opt_name, opt_skip, click.Argument(['arg'])])

    values = scripts.template_values_from_command(command, ignore_keys=['skip'])
    assert values == {'name': 'alice'}

    names = scripts.option_names_from_command(command, ignore_keys=['skip'])
    assert names == ['name']
