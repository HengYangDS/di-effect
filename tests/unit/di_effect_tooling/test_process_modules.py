"""Tests for di_effect_tooling.process.modules."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.process.modules as process_modules

# ============================================================================
# Tests
# ============================================================================


def test_module_available_detects_builtin_module():
    assert process_modules.module_available('sys') is True


def test_require_module_emits_hint_when_missing(monkeypatch):
    messages = []
    monkeypatch.setattr(process_modules, 'module_available', lambda _name: False)
    monkeypatch.setattr(process_modules, 'emit_line', messages.append)
    assert not process_modules.require_module(
        'missing.module',
        install_hint='Install missing module.',
    )
    assert messages == ['Install missing module.']


def test_require_module_passes_when_available(monkeypatch):
    messages = []
    monkeypatch.setattr(process_modules, 'module_available', lambda _name: True)
    monkeypatch.setattr(process_modules, 'emit_line', messages.append)
    assert process_modules.require_module('sys', install_hint='unused')
    assert messages == []
