"""Tests for di_effect_tooling.mcp.runtime.configuration.target_rules."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_core.exceptions.configuration.config import ConfigError
from di_effect_tooling.mcp.runtime.configuration.target_rules import LOCAL_CLIENT_TARGET
from di_effect_tooling.mcp.runtime.configuration.target_rules import McpTargetRules
from di_effect_tooling.mcp.runtime.configuration.target_rules import apply_mcp_target_payload
from di_effect_tooling.mcp.runtime.configuration.target_rules import load_mcp_target_rules
from di_effect_tooling.mcp.runtime.configuration.target_rules import resolve_targets_config_path
from tests._factories import repository_root

# ============================================================================
# Tests
# ============================================================================


def test_load_mcp_target_rules_parses_aliases_and_default_target() -> None:
    rules = load_mcp_target_rules(root=repository_root())
    assert rules.schema_version == 1
    assert rules.default_target == 'default'
    assert rules.canonical_target('ai') == LOCAL_CLIENT_TARGET
    assert rules.canonical_target('junie') == LOCAL_CLIENT_TARGET
    assert rules.has_target('repo-local-ai') is True


def test_apply_mcp_target_payload_replaces_semantic_memory_and_strips_local_metadata() -> None:
    rules = load_mcp_target_rules(root=repository_root())
    payload = {
        'mcpServers': {
            'memory': {
                'command': 'npx',
                'args': ['-y', 'mcp-ai-memory@2.0.1'],
                'env': {'DATABASE_URL': 'sqlite:///var/tools/mcp/memory/memory.db'},
            },
            'memory-lite': {
                'command': 'npx',
                'args': ['-y', '@modelcontextprotocol/server-memory@2026.1.26'],
                '_meta': {'description': 'Fallback memory', 'priority': 'P2'},
            },
            'desktop-commander': {
                'command': 'npx',
                'args': ['-y', '@wonderwhy-er/desktop-commander@0.2.37'],
                '_meta': {'description': 'desktop', 'priority': 'P2'},
            },
            'filesystem': {'command': 'npx'},
        }
    }

    adapted = apply_mcp_target_payload(payload, target='ai', rules=rules)

    assert adapted is not None
    assert adapted['mcpServers']['memory']['args'] == [
        '-y',
        '@modelcontextprotocol/server-memory@2026.1.26',
    ]
    assert '_meta' not in adapted['mcpServers']['memory']
    assert '_meta' not in adapted['mcpServers']['desktop-commander']
    assert 'env' not in adapted['mcpServers']['memory']
    assert adapted['mcpServers']['desktop-commander'] == {
        'command': 'npx',
        'args': ['-y', '@wonderwhy-er/desktop-commander@0.2.37'],
    }
    assert payload['mcpServers']['memory']['args'] == ['-y', 'mcp-ai-memory@2.0.1']
    assert '_meta' in payload['mcpServers']['desktop-commander']


def test_apply_mcp_target_payload_preserves_default_target_payload() -> None:
    rules = load_mcp_target_rules(root=repository_root())
    payload = {'mcpServers': {'filesystem': {'command': 'npx'}}}

    adapted = apply_mcp_target_payload(payload, target='default', rules=rules)

    assert adapted == payload


def test_resolve_targets_config_path_rejects_empty_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv('DI_EFFECT_MCP_TARGETS_CONFIG', '   ')
    with pytest.raises(ConfigError, match='Empty MCP targets config path override'):
        resolve_targets_config_path()


def test_target_rules_reject_unknown_target() -> None:
    rules = McpTargetRules.from_mapping(
        {
            'schema_version': 1,
            'default_target': 'default',
            'aliases': {},
            'targets': {
                'default': {
                    'description': 'default target',
                }
            },
        }
    )
    with pytest.raises(ConfigError, match='Unknown MCP target'):
        rules.canonical_target('missing')
