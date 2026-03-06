"""Tests for di_effect_tooling.mcp.runtime.assembly."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

from di_effect_core.exceptions.config import ConfigError
from di_effect_tooling.mcp.runtime.assembly import McpAssembly
from di_effect_tooling.mcp.runtime.assembly import load_mcp_assembly
from di_effect_tooling.mcp.runtime.assembly import resolve_assembly_config_path

# ============================================================================
# Helpers
# ============================================================================


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[3]


# ============================================================================
# Tests
# ============================================================================


def test_load_mcp_assembly_parses_aliases_and_default_profile():
    assembly = load_mcp_assembly(root=_repo_root())
    assert assembly.default_profile == 'default'
    assert assembly.canonical_profile('agentic-core') == 'default'
    assert assembly.canonical_profile('agentic-verify') == 'data-platform'
    assert 'agentic-team' in assembly.available_profiles()


def test_profile_resources_default_and_docs_memory():
    assembly = load_mcp_assembly(root=_repo_root())
    assert assembly.profile_resources('default') == (
        'mcp.shared.json',
        'mcp.memory-base.shared.json',
    )
    assert assembly.profile_resources('docs-memory') == (
        'mcp.shared.json',
        'mcp.memory-base.shared.json',
        'mcp.docs.shared.json',
        'mcp.memory.shared.json',
    )


def test_gate_required_servers_match_agentic_memory_plan():
    assembly = load_mcp_assembly(root=_repo_root())
    required = list(assembly.resolve_gate_required_servers('agentic-memory', 'plan'))
    assert required == [
        'di-effect-ssot',
        'di-effect-runbook',
        'context7',
        'docs-mcp-server',
        'memory',
        'local-skills',
        'skills-search',
    ]


def test_gate_required_servers_match_data_platform_validate():
    assembly = load_mcp_assembly(root=_repo_root())
    required = list(assembly.resolve_gate_required_servers('agentic-verify', 'validate'))
    assert required == [
        'di-effect-ssot',
        'di-effect-agents',
        'mysql',
        'mssql-reader',
        'duckdb',
    ]


def test_gate_required_servers_match_agentic_team_release():
    assembly = load_mcp_assembly(root=_repo_root())
    required = list(assembly.resolve_gate_required_servers('agentic-team', 'release'))
    assert required == [
        'di-effect-agents',
        'di-effect-runbook',
        'youtrack',
    ]


def test_gate_profile_edit_override_removes_docs_server():
    assembly = load_mcp_assembly(root=_repo_root())
    required = list(assembly.resolve_gate_required_servers('agentic-memory', 'edit'))
    assert required == [
        'di-effect-ssot',
        'filesystem',
        'context7',
        'memory',
        'local-skills',
    ]


def test_resolve_assembly_config_path_rejects_empty_env(monkeypatch):
    monkeypatch.setenv('DI_EFFECT_MCP_ASSEMBLY_CONFIG', '   ')
    with pytest.raises(ConfigError, match='Empty MCP assembly config path override'):
        resolve_assembly_config_path()


def test_assembly_from_mapping_rejects_missing_provider_selection():
    with pytest.raises(
        ConfigError,
        match='Profile does not select providers for all capabilities',
    ):
        McpAssembly.from_mapping(
            {
                'default_profile': 'default',
                'capability_order': ['foundation'],
                'gate_stages': ['plan'],
                'contract_profiles': ['default'],
                'aliases': {},
                'capabilities': {
                    'foundation': {
                        'cardinality': 'one',
                    }
                },
                'components': {
                    'base': {
                        'resource': 'mcp.shared.json',
                        'servers': ['filesystem'],
                    }
                },
                'providers': {
                    'foundation': {
                        'standard': {
                            'components': ['base'],
                        }
                    }
                },
                'profiles': {
                    'default': {
                        'providers': {},
                    }
                },
                'gate': {
                    'base': {
                        'plan': ['filesystem'],
                    }
                },
            }
        )
