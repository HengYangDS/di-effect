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
    monkeypatch.setattr(
        process_modules,
        'emit_report',
        lambda message, **_kwargs: messages.append(message),
    )
    assert not process_modules.require_module(
        'missing.module',
        install_hint='Install missing module.',
    )
    report = messages[-1]
    assert report.startswith('Python Module Not Available\n')
    assert 'Summary' in report
    assert 'missing.module' in report
    assert 'Hint' in report
    assert 'Install missing module.' in report


def test_require_module_passes_when_available(monkeypatch):
    messages = []
    monkeypatch.setattr(process_modules, 'module_available', lambda _name: True)
    monkeypatch.setattr(
        process_modules,
        'emit_report',
        lambda message, **_kwargs: messages.append(message),
    )
    assert process_modules.require_module('sys', install_hint='unused')
    assert messages == []
