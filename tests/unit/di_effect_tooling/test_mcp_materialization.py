"""Tests for di_effect_tooling.mcp.runtime.materialization."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.mcp.runtime.catalog import load_mcp_catalog
from di_effect_tooling.mcp.runtime.materialization import materialize_catalog_component_payload
from di_effect_tooling.mcp.runtime.materialization import materialize_catalog_resource_payloads

# ============================================================================
# Helpers
# ============================================================================


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[3]


# ============================================================================
# Tests
# ============================================================================


def test_materialize_catalog_component_payload_uses_comment_and_source_server_names():
    payload = materialize_catalog_component_payload(
        'memory_semantic',
        {
            'comment': 'Memory overlay additions for semantic and local persistent memory.',
            'exports': (
                {
                    'id': 'memory-semantic-graph',
                    'server_id': 'memory-semantic-graph',
                    'source_server': 'memory',
                    'export_name': 'memory',
                    'replaces': ('memory-base-graph',),
                },
                {
                    'id': 'memory-local',
                    'server_id': 'memory-local',
                    'source_server': 'memory-local',
                    'export_name': 'memory-local',
                    'replaces': (),
                },
            ),
        },
        servers={
            'memory-semantic-graph': {
                'payload': {
                    'command': 'npx',
                    'args': ['-y', 'mcp-ai-memory@2.0.1'],
                }
            },
            'memory-local': {
                'payload': {
                    'command': 'npx',
                    'args': ['-y', '@j0hanz/memory-mcp@1.7.0'],
                }
            },
        },
    )

    assert payload == {
        '_comment': 'Memory overlay additions for semantic and local persistent memory.',
        'mcpServers': {
            'memory': {
                'command': 'npx',
                'args': ['-y', 'mcp-ai-memory@2.0.1'],
            },
            'memory-local': {
                'command': 'npx',
                'args': ['-y', '@j0hanz/memory-mcp@1.7.0'],
            },
        },
    }


def test_materialize_catalog_resource_payloads_reads_repo_catalog():
    catalog = load_mcp_catalog(root=_repo_root())
    payloads = materialize_catalog_resource_payloads(catalog)

    assert 'mcp.memory.shared.json' in payloads
    assert payloads['mcp.memory.shared.json']['_comment'] == (
        'Memory overlay additions for semantic and local persistent memory.'
    )
    assert payloads['mcp.memory.shared.json']['mcpServers']['memory']['args'] == [
        '-y',
        'mcp-ai-memory@2.0.1',
    ]
    assert payloads['mcp.memory-base.shared.json']['mcpServers']['memory-lite']['args'] == [
        '-y',
        '@modelcontextprotocol/server-memory@2026.1.26',
    ]
