"""Tests for di_effect_ai.tooling.registry."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_ai.tooling.registry import ToolRegistry
from di_effect_ai.tooling.registry import ToolSpec

# ============================================================================
# Tests
# ============================================================================


def test_tool_spec_normalization() -> None:
    tool = ToolSpec(name=' tool ', handler=lambda: 'ok', description=' desc ')
    assert tool.name == 'tool'
    assert tool.description == 'desc'


def test_tool_registry_register_and_get() -> None:
    registry = ToolRegistry()
    tool = ToolSpec(name='tool', handler=lambda value: value + 1)
    registry.register(tool)
    assert registry.get('tool') is tool
    assert registry.list_tools() == (tool,)


def test_tool_registry_invoke() -> None:
    registry = ToolRegistry()
    tool = ToolSpec(name='tool', handler=lambda value: value + 1)
    registry.register(tool)
    assert registry.invoke('tool', 1) == 2


def test_tool_registry_missing_tool() -> None:
    registry = ToolRegistry()
    with pytest.raises(KeyError):
        registry.invoke('missing')
