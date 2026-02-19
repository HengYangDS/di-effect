"""Tests for doctor script helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib
import re
import sys
import types
from pathlib import Path

import click
import pytest
import typer

import di_effect_cli.doctor as doctor_pkg
from di_effect_cli.doctor import app as doctor_app
from di_effect_cli.doctor import scripts
from di_effect_core.injector.core import Injector

# ============================================================================
# Helpers
# ============================================================================


def _write_script(path: Path, content: str) -> None:
    """Internal helper for write script."""
    path.write_text(content, encoding='utf-8')


# ============================================================================
# Tests
# ============================================================================


def test_doctor_main_invokes_app(monkeypatch):
    calls = {}

    def _run() -> None:
        calls['called'] = True

    monkeypatch.setattr(doctor_pkg, '_build_app', lambda: _run)
    assert doctor_pkg.main() == 0
    assert calls['called'] is True


def test_module_name_from_path_slug():
    name = scripts._module_name_from_path(Path('Some Dir/Script Name.py'))
    assert name.startswith('cli_')
    assert re.fullmatch(r'cli_[a-z0-9_]+', name) is not None


def test_load_injector_invalid_format():
    with pytest.raises(ValueError):
        scripts._load_injector('invalid')


def test_load_injector_default():
    injector = scripts._load_injector(None)
    assert isinstance(injector, Injector)


def test_load_injector_requires_callable(monkeypatch):
    module = types.ModuleType('doctor_factory_module')
    module.build = object()
    monkeypatch.setitem(sys.modules, 'doctor_factory_module', module)
    with pytest.raises(TypeError):
        scripts._load_injector('doctor_factory_module:build')


def test_load_injector_requires_injector_return(monkeypatch):
    module = types.ModuleType('doctor_factory_module_return')

    def build():
        return object()

    module.build = build
    monkeypatch.setitem(sys.modules, 'doctor_factory_module_return', module)
    with pytest.raises(TypeError):
        scripts._load_injector('doctor_factory_module_return:build')


def test_load_script_app_missing_path(tmp_path):
    with pytest.raises(ValueError, match='Script not found'):
        scripts._load_script_app(tmp_path / 'missing.py')


def test_load_script_app_invalid_spec(tmp_path, monkeypatch):
    script_path = tmp_path / 'bad_spec.py'
    _write_script(script_path, 'app = None\n')

    class DummySpec:
        loader = None

    monkeypatch.setattr(importlib.util, 'spec_from_file_location', lambda *_a, **_k: DummySpec())
    with pytest.raises(ValueError, match='Unable to load script'):
        scripts._load_script_app(script_path)


def test_load_script_app_doctor_path(monkeypatch, tmp_path):
    doctor_path = tmp_path / 'di_effect_cli' / 'doctor.py'
    doctor_path.parent.mkdir(parents=True, exist_ok=True)
    _write_script(doctor_path, '# doctor stub\n')
    sentinel = object()
    monkeypatch.setattr(doctor_app, '_build_app', lambda: sentinel)
    assert scripts._load_script_app(doctor_path) is sentinel


def test_load_script_app_requires_app(tmp_path):
    script_path = tmp_path / 'no_app.py'
    _write_script(script_path, 'value = 1\n')
    with pytest.raises(ValueError, match='Typer app'):
        scripts._load_script_app(script_path)


def test_load_script_app_returns_app(tmp_path):
    script_path = tmp_path / 'has_app.py'
    _write_script(script_path, 'class Demo:\n    pass\n\napp = Demo()\n')
    app = scripts._load_script_app(script_path)
    assert app.__class__.__name__ == 'Demo'


def test_select_command_handles_groups():
    app = typer.Typer()

    @app.command()
    def first() -> None:
        return None

    @app.command()
    def second() -> None:
        return None

    with pytest.raises(ValueError, match='Multiple commands'):
        scripts._select_command(app, None)
    with pytest.raises(ValueError, match='Unknown command'):
        scripts._select_command(app, 'missing')
    selected = scripts._select_command(app, 'first')
    assert selected.name == 'first'


def test_select_command_single_command_default():
    app = typer.Typer()

    @app.command()
    def only() -> None:
        return None

    selected = scripts._select_command(app, None)
    assert selected.name == 'only'


def test_select_command_group_single(monkeypatch):
    group = click.Group()

    @group.command()
    def only() -> None:
        return None

    monkeypatch.setattr('typer.main.get_command', lambda _app: group)
    selected = scripts._select_command(object(), None)
    assert selected.name == 'only'


def test_template_value_for_param_variants():
    opt = click.Option(['--tags'], multiple=True, default=('a', 'b'))
    assert scripts._template_value_for_param(opt) == ['a', 'b']

    opt = click.Option(['--tags'], multiple=True, default=())
    assert scripts._template_value_for_param(opt) == []

    opt = click.Option(['--name'], default='alice')
    assert scripts._template_value_for_param(opt) == 'alice'

    opt = click.Option(['--flag'], type=click.BOOL)
    assert scripts._template_value_for_param(opt) is False

    opt = click.Option(['--count'], type=click.INT)
    assert scripts._template_value_for_param(opt) == 0

    opt = click.Option(['--ratio'], type=click.FLOAT)
    assert scripts._template_value_for_param(opt) == 0.0

    opt = click.Option(['--other'])
    assert scripts._template_value_for_param(opt) == ''


def test_template_value_for_param_multiple_no_default():
    param = types.SimpleNamespace(default=None, multiple=True, type=None)
    assert scripts._template_value_for_param(param) == []


def test_template_values_and_option_names():
    opt_name = click.Option(['--name'], default='alice')
    opt_skip = click.Option(['--skip'], default='ignored')
    command = types.SimpleNamespace(params=[opt_name, opt_skip, click.Argument(['arg'])])

    values = scripts._template_values_from_command(command, ignore_keys=['skip'])
    assert values == {'name': 'alice'}

    names = scripts._option_names_from_command(command, ignore_keys=['skip'])
    assert names == ['name']
