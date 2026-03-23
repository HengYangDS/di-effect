"""Tests for di_effect_tooling.repo.print_tool_stack_default."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo import print_tool_stack_default as module
from di_effect_tooling.repo.tool_stack_defaults import AUTONOMY_COMPOSE_REL

# ============================================================================
# Tests
# ============================================================================


def test_main_prints_supported_tool_stack_default(monkeypatch):
    emitted = []
    monkeypatch.setattr(module, 'emit_line', emitted.append)

    code = module.main(['autonomy.compose_rel'])

    assert code == 0
    assert emitted == [AUTONOMY_COMPOSE_REL]


def test_main_rejects_unknown_tool_stack_default_key(monkeypatch):
    emitted = []
    monkeypatch.setattr(module, 'emit_line', emitted.append)

    code = module.main(['unknown.key'])

    assert code == 2
    assert any('Unsupported tool-stack default key' in line for line in emitted)
