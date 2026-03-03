"""Tests for di_effect_tooling.mcp.runtime.venv."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.mcp.runtime import venv as venv_module

# ============================================================================
# Tests
# ============================================================================


def test_parse_install_spec_extracts_name_and_specifier():
    parsed = venv_module._parse_install_spec('anyio>=4.5')
    assert parsed == ('anyio', '>=4.5')


def test_version_satisfies_for_simple_bounds():
    assert venv_module._version_satisfies('4.5.0', '>=4.5') is True
    assert venv_module._version_satisfies('4.4.9', '>=4.5') is False


def test_ensure_module_import_skips_install_when_spec_satisfied(monkeypatch):
    calls = []
    monkeypatch.setattr(venv_module, '_check_import', lambda *_args: True)
    monkeypatch.setattr(venv_module, '_check_install_spec', lambda *_args: True)
    monkeypatch.setattr(venv_module, '_install_spec', lambda *_args: calls.append('install'))
    venv_module._ensure_module_import('python', 'anyio', 'anyio>=4.5')
    assert calls == []


def test_ensure_mcp_installs_when_version_is_not_satisfied(monkeypatch):
    installed = []
    monkeypatch.setattr(venv_module, '_check_import', lambda *_args: True)
    monkeypatch.setattr(venv_module, '_check_install_spec', lambda *_args: False)
    monkeypatch.setattr(venv_module, '_install_spec', lambda _python, spec: installed.append(spec))
    venv_module._ensure_mcp('python', 'mcp>=1.0.0')
    assert installed == ['mcp>=1.0.0']
