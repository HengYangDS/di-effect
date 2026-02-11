"""Tests for doctor diagnostics helpers."""

import sys
import types

import pytest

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


@pytest.mark.requires_optional('typer')
def test_doctor_cli_json_output(monkeypatch):
    try:
        from typer.testing import CliRunner
    except Exception:
        pytest.skip('typer not available')

    monkeypatch.setattr(doctor_module, '_load_injector', lambda _factory: _build_injector())
    app = doctor_module._build_app()
    result = CliRunner().invoke(app, ['doctor', 'graph', '--json'])
    assert result.exit_code == 0
    assert '"registry_version"' in result.output
