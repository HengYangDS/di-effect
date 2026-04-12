"""Tests for scripts.run.run_mcp_inspector helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from scripts.run import run_mcp_inspector
from tests._json import write_json_document_file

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
    write_json_document_file(path, payload, indent=None)
    assert run_mcp_inspector._validate_rendered_contract(path) == []  # noqa: SLF001


def test_validate_rendered_contract_reports_missing_endpoint(tmp_path: Path):
    path = tmp_path / 'mcp.json'
    payload = {'mcpServers': {'broken': {'args': ['--help']}}}
    write_json_document_file(path, payload, indent=None)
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
    write_json_document_file(path, payload, indent=None)
    issues = run_mcp_inspector._validate_rendered_contract(path)  # noqa: SLF001
    assert issues
    assert '<your-gitlab-host>' in issues[0]


def test_run_inspector_probe_uses_shared_npx_resolution(monkeypatch, tmp_path: Path):
    captured = {}
    monkeypatch.setattr(
        run_mcp_inspector,
        'resolve_npx_command',
        lambda package, install_hint: ['/usr/bin/npx', '--yes', package],
    )

    def _fake_run_command(command, **kwargs):  # noqa: ANN001
        captured['command'] = list(command)
        _ = kwargs
        return type('Result', (), {'returncode': 0, 'stdout': '', 'stderr': ''})()

    monkeypatch.setattr(run_mcp_inspector, 'run_command', _fake_run_command)

    code = run_mcp_inspector._run_inspector_probe(  # noqa: SLF001
        type(
            'Args',
            (),
            {'inspector_package': '@modelcontextprotocol/inspector', 'inspector_timeout': 30},
        )(),
        tmp_path,
    )

    assert code == 0
    assert captured['command'] == [
        '/usr/bin/npx',
        '--yes',
        '@modelcontextprotocol/inspector',
        '--help',
    ]


def test_run_inspector_probe_returns_one_when_npx_resolution_fails(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(
        run_mcp_inspector,
        'resolve_npx_command',
        lambda package, install_hint: (_ for _ in ()).throw(SystemExit(1)),
    )

    code = run_mcp_inspector._run_inspector_probe(  # noqa: SLF001
        type(
            'Args',
            (),
            {'inspector_package': '@modelcontextprotocol/inspector', 'inspector_timeout': 30},
        )(),
        tmp_path,
    )

    assert code == 1
