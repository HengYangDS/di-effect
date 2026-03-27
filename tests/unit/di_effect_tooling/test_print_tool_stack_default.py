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
    monkeypatch.setattr(module, 'emit_line', emitted.append)

    code = module.main(['unknown.key'])

    assert code == 2
    assert any('Unsupported tool-stack default key' in line for line in emitted)
