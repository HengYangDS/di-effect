"""Tests for di_effect_tooling.process.modules."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_tooling.process.modules as process_modules
from tests.unit.di_effect_tooling.support.reporting import capture_emit_lines

# ============================================================================
# Tests
# ============================================================================


def test_module_available_detects_builtin_module() -> None:
    assert process_modules.module_available('sys') is True


def test_require_module_emits_hint_when_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(process_modules, 'module_available', lambda _name: False)
    messages = capture_emit_lines(monkeypatch, process_modules, attr='emit_report')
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


def test_require_module_passes_when_available(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(process_modules, 'module_available', lambda _name: True)
    messages = capture_emit_lines(monkeypatch, process_modules, attr='emit_report')
    assert process_modules.require_module('sys', install_hint='unused')
    assert messages == []
