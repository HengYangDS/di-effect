"""Tests for di_effect_tooling.mcp.runtime.targets."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

from di_effect_core.exceptions.config import ConfigError
from di_effect_tooling.mcp.runtime.targets import LOCAL_CLIENT_TARGET
from di_effect_tooling.mcp.runtime.targets import McpTargetRules
from di_effect_tooling.mcp.runtime.targets import apply_mcp_target_payload
from di_effect_tooling.mcp.runtime.targets import load_mcp_target_rules
from di_effect_tooling.mcp.runtime.targets import resolve_targets_config_path

# ============================================================================
# Helpers
# ============================================================================


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[3]


# ============================================================================
# Tests
# ============================================================================


def test_load_mcp_target_rules_parses_aliases_and_default_target():
    rules = load_mcp_target_rules(root=_repo_root())
    assert rules.schema_version == 1
    assert rules.default_target == 'default'
    assert rules.canonical_target('ai') == LOCAL_CLIENT_TARGET
    assert rules.canonical_target('junie') == LOCAL_CLIENT_TARGET
    assert rules.has_target('repo-local-ai') is True


def test_apply_mcp_target_payload_replaces_semantic_memory_and_preserves_desktop_commander():
    rules = load_mcp_target_rules(root=_repo_root())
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
    assert 'env' not in adapted['mcpServers']['memory']
    assert '_meta' not in adapted['mcpServers']['memory']
    assert '_meta' not in adapted['mcpServers']['memory-lite']
    assert adapted['mcpServers']['desktop-commander'] == payload['mcpServers']['desktop-commander']
    assert payload['mcpServers']['memory']['args'] == ['-y', 'mcp-ai-memory@2.0.1']


def test_apply_mcp_target_payload_preserves_default_target_payload():
    rules = load_mcp_target_rules(root=_repo_root())
    payload = {
        'mcpServers': {
            'filesystem': {
                'command': 'npx',
                '_meta': {'description': 'Repo-scoped filesystem'},
            }
        }
    }

    adapted = apply_mcp_target_payload(payload, target='default', rules=rules)

    assert adapted == payload


def test_resolve_targets_config_path_rejects_empty_env(monkeypatch):
    monkeypatch.setenv('DI_EFFECT_MCP_TARGETS_CONFIG', '   ')
    with pytest.raises(ConfigError, match='Empty MCP targets config path override'):
        resolve_targets_config_path()


def test_target_rules_reject_unknown_target():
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
