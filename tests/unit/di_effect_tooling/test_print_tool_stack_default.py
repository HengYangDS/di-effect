"""Tests for di_effect_tooling.repo.print_tool_stack_default."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.repo.print_tool_stack_default as module
from di_effect_tooling.repo.tool_stack_defaults import AUTONOMY_COMPOSE_REL
from di_effect_tooling.repo.tool_stack_defaults import DATAHUB_COMPOSE_REL

# ============================================================================
# Tests
# ============================================================================


def test_main_prints_supported_tool_stack_default(monkeypatch):
    emitted = []
    monkeypatch.setattr(module, 'emit_line', emitted.append)

    code = module.main(['autonomy.compose_rel'])

    assert code == 0
    assert emitted == [AUTONOMY_COMPOSE_REL]


def test_main_prints_datahub_tool_stack_default(monkeypatch):
    emitted = []
    monkeypatch.setattr(module, 'emit_line', emitted.append)

    code = module.main(['datahub.compose_rel'])

    assert code == 0
    assert emitted == [DATAHUB_COMPOSE_REL]


def test_main_prints_autonomy_gate_image(monkeypatch):
    emitted = []
    monkeypatch.setattr(module, 'emit_line', emitted.append)
    monkeypatch.setattr(module, 'autonomy_gate_image', lambda: 'di-effect-autonomy-gate:test')

    code = module.main(['autonomy.gate_image'])

    assert code == 0
    assert emitted == ['di-effect-autonomy-gate:test']


def test_main_rejects_unknown_tool_stack_default_key(monkeypatch):
    emitted = []
    monkeypatch.setattr(module, 'emit_report', lambda message, **_kwargs: emitted.append(message))

    code = module.main(['unknown.key'])

    assert code == 2
    report = emitted[-1]
    assert report.startswith('Tool Stack Default Key Error\n')
    assert 'Unsupported tool-stack default key.' in report
    assert 'unknown.key' in report
    assert 'Supported Keys' in report


def test_main_rejects_missing_tool_stack_default_key(monkeypatch):
    emitted = []
    monkeypatch.setattr(module, 'emit_report', lambda message, **_kwargs: emitted.append(message))

    code = module.main([])

    assert code == 2
    report = emitted[-1]
    assert report.startswith('Tool Stack Default Usage Error\n')
    assert 'Expected exactly one tool-stack default key.' in report
    assert 'Supported Keys' in report
