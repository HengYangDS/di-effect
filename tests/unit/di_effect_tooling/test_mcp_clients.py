"""Tests for di_effect_tooling.mcp.runtime.clients."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_tooling.mcp.runtime.clients as module
from di_effect_tooling.mcp.runtime.clients import available_client_names
from di_effect_tooling.mcp.runtime.clients import resolve_clients

# ============================================================================
# Tests
# ============================================================================


def test_available_client_names_contains_expected_defaults():
    names = available_client_names()
    assert names == ['ai', 'junie']


def test_resolve_clients_deduplicates_selection_order():
    clients = resolve_clients('ai,ai,junie', strict=True)
    assert [item['key'] for item in clients] == ['ai', 'junie']


def test_resolve_clients_raises_on_unknown_when_strict():
    with pytest.raises(ValueError, match='Unknown MCP clients'):
        resolve_clients('ai,unknown', strict=True)


def test_default_ai_path_honors_env_override(monkeypatch):
    monkeypatch.setenv(module.AI_MCP_CONFIG_ENV, '/tmp/ai-mcp.json')

    assert module.default_ai_path() == '/tmp/ai-mcp.json'


def test_default_junie_path_honors_env_override(monkeypatch):
    monkeypatch.setenv(module.JUNIE_MCP_CONFIG_ENV, '/tmp/junie-mcp.json')

    assert module.default_junie_path() == '/tmp/junie-mcp.json'


def test_resolve_clients_uses_env_overrides_for_default_paths(monkeypatch):
    monkeypatch.setenv(module.AI_MCP_CONFIG_ENV, '/tmp/ai-mcp.json')
    monkeypatch.setenv(module.JUNIE_MCP_CONFIG_ENV, '/tmp/junie-mcp.json')

    clients = resolve_clients(None, strict=True)

    assert clients == [
        {
            'key': 'junie',
            'label': 'Junie',
            'config_path': '/tmp/junie-mcp.json',
        },
        {
            'key': 'ai',
            'label': 'AI Assistant',
            'config_path': '/tmp/ai-mcp.json',
        },
    ]
