"""Tests for public MCP profile projection helpers."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.mcp.runtime.configuration.projections.construct_profile import (
    build_mcp_profile_payload,
)
from tests._factories import repository_root

# ============================================================================
# Tests
# ============================================================================


def test_build_mcp_profile_payload_renders_agentic_profile_from_ssot() -> None:
    payload = build_mcp_profile_payload(
        root=repository_root(),
        profile='agentic-memory',
        python_cmd='python',
    )

    servers = payload['mcpServers']

    assert 'di-effect-ssot' in servers
    assert 'local-skills' in servers
    assert servers['memory']['args'] == ['-y', 'mcp-ai-memory@2.0.1']


def test_build_mcp_profile_payload_applies_repo_local_target_rules() -> None:
    payload = build_mcp_profile_payload(
        root=repository_root(),
        profile='agentic-memory',
        target='repo-local',
        python_cmd='python',
    )

    memory = payload['mcpServers']['memory']

    assert memory['args'] == ['-y', '@modelcontextprotocol/server-memory@2026.1.26']
    assert all('_meta' not in server for server in payload['mcpServers'].values())
    assert 'env' not in memory
