"""Tests for scripts.run.run_mcp_inspector helpers."""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path

from scripts.run import run_mcp_inspector

# ============================================================================
# Tests
# ============================================================================


def test_validate_rendered_contract_accepts_command_and_url_servers(tmp_path: Path):
    path = tmp_path / 'mcp.json'
    payload = {
        'mcpServers': {
            'filesystem': {
                'command': 'npx',
                'args': ['-y', '@modelcontextprotocol/server-filesystem'],
            },
            'docs-mcp-server': {'url': 'http://localhost:6280/sse'},
        }
    }
    path.write_text(json.dumps(payload), encoding='utf-8')
    assert run_mcp_inspector._validate_rendered_contract(path) == []  # noqa: SLF001


def test_validate_rendered_contract_reports_missing_endpoint(tmp_path: Path):
    path = tmp_path / 'mcp.json'
    payload = {'mcpServers': {'broken': {'args': ['--help']}}}
    path.write_text(json.dumps(payload), encoding='utf-8')
    issues = run_mcp_inspector._validate_rendered_contract(path)  # noqa: SLF001
    assert issues
    assert 'must define a non-empty "command" or "url"' in issues[0]


def test_validate_rendered_contract_reports_placeholder_url(tmp_path: Path):
    path = tmp_path / 'mcp.json'
    payload = {
        'mcpServers': {
            'gitlab': {'url': 'https://<your-gitlab-host>/api/v4/mcp'},
        }
    }
    path.write_text(json.dumps(payload), encoding='utf-8')
    issues = run_mcp_inspector._validate_rendered_contract(path)  # noqa: SLF001
    assert issues
    assert '<your-gitlab-host>' in issues[0]
