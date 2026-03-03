"""Tests for di_effect_tooling.mcp.cli."""

# ============================================================================
# Imports
# ============================================================================

import subprocess

import pytest

from di_effect_tooling.mcp import cli as cli_module
from di_effect_tooling.mcp.runtime.spec import McpRuntimeSpec

# ============================================================================
# Helpers
# ============================================================================


def _runtime_spec() -> McpRuntimeSpec:
    return McpRuntimeSpec(
        mcp_version='mcp>=1.0.0',
        repo_packages=(),
        runtime_import_checks=(),
        runtime_attr_checks=(),
        default_server_names=('di-effect-ssot',),
        default_timeout=20,
        smoke_tool_calls=(),
    )


# ============================================================================
# Tests
# ============================================================================


def test_resolve_shared_overlay_raises_for_missing_shared_config(tmp_path):
    missing = tmp_path / 'missing.json'
    with pytest.raises(SystemExit, match='Shared MCP config not found'):
        cli_module._resolve_shared_overlay(
            str(tmp_path),
            'python',
            shared_config=str(missing),
            skip_shared=False,
            profile='default',
        )


def test_resolve_shared_overlay_raises_for_unknown_profile(tmp_path):
    with pytest.raises(SystemExit, match='Unknown MCP profile'):
        cli_module._resolve_shared_overlay(
            str(tmp_path),
            'python',
            shared_config=None,
            skip_shared=False,
            profile='unknown',
        )


def test_resolve_shared_overlay_gitlab_profile_uses_template(monkeypatch, tmp_path):
    monkeypatch.setattr(
        cli_module,
        'load_gitlab_shared_template_text',
        lambda: (
            '{"mcpServers":{"gitlab":{"command":"${MCP_PYTHON}","args":["--root","${REPO_ROOT}"]}}}'
        ),
    )
    payload = cli_module._resolve_shared_overlay(
        str(tmp_path),
        'python',
        shared_config=None,
        skip_shared=False,
        profile='gitlab-first',
    )
    assert payload['mcpServers']['gitlab']['command'] == 'python'


def test_resolve_shared_overlay_docs_memory_profile_merges_over_default(monkeypatch, tmp_path):
    monkeypatch.setattr(
        cli_module,
        'load_shared_template_text',
        lambda: (
            '{'
            '"mcpServers":{'
            '"filesystem":{"command":"npx","args":["@modelcontextprotocol/server-filesystem@2026.1.14"]},'
            '"memory":{"command":"npx","args":["@modelcontextprotocol/server-memory@2026.1.26"]}'
            '}'
            '}'
        ),
    )
    monkeypatch.setattr(
        cli_module,
        'load_docs_memory_shared_template_text',
        lambda: (
            '{'
            '"mcpServers":{'
            '"context7":{"command":"npx","args":["@upstash/context7-mcp@2.1.2"]},'
            '"memory":{"command":"npx","args":["mcp-ai-memory@2.0.1"]}'
            '}'
            '}'
        ),
    )
    payload = cli_module._resolve_shared_overlay(
        str(tmp_path),
        'python',
        shared_config=None,
        skip_shared=False,
        profile='docs-memory',
    )
    servers = payload['mcpServers']
    assert 'filesystem' in servers
    assert 'context7' in servers
    assert servers['memory']['args'] == ['mcp-ai-memory@2.0.1']


def test_install_fails_fast_when_shared_config_path_missing(monkeypatch, tmp_path):
    monkeypatch.setattr(cli_module, 'apply_cli_options', lambda *args, **kwargs: None)
    monkeypatch.setattr(cli_module, 'resolve_repo_root', lambda *_args: tmp_path)
    monkeypatch.setattr(cli_module, 'load_mcp_runtime_spec', lambda **_kwargs: _runtime_spec())
    monkeypatch.setattr(cli_module, 'resolve_mcp_python', lambda *_args, **_kwargs: 'python')
    monkeypatch.setattr(cli_module, 'load_template_text', lambda: '{"mcpServers":{}}')
    with pytest.raises(SystemExit, match='Shared MCP config not found'):
        cli_module.install(
            None,
            shared_config=str(tmp_path / 'missing.json'),
            skip_shared=False,
            clients=None,
            skip_ai=False,
            skip_venv=True,
            skip_pycharm=True,
            junie_config=None,
            ai_config=None,
            pycharm_servers=None,
            pycharm_config_root=None,
            profile='default',
        )


def test_render_fails_fast_when_shared_config_path_missing(monkeypatch, tmp_path):
    monkeypatch.setattr(cli_module, 'apply_cli_options', lambda *args, **kwargs: None)
    monkeypatch.setattr(cli_module, 'resolve_repo_root', lambda *_args: tmp_path)
    monkeypatch.setattr(cli_module, 'resolve_mcp_python', lambda *_args, **_kwargs: 'python')
    monkeypatch.setattr(cli_module, 'load_template_text', lambda: '{"mcpServers":{}}')
    with pytest.raises(SystemExit, match='Shared MCP config not found'):
        cli_module.render(
            None,
            shared_config=str(tmp_path / 'missing.json'),
            skip_shared=False,
            output_path=None,
            profile='default',
        )


def test_doctor_returns_success_when_checks_pass(monkeypatch, tmp_path):
    config_parent = tmp_path / '.junie' / 'mcp'
    config_parent.mkdir(parents=True)
    monkeypatch.setattr(cli_module, 'apply_cli_options', lambda *args, **kwargs: None)
    monkeypatch.setattr(cli_module, 'resolve_repo_root', lambda *_args: tmp_path)
    monkeypatch.setattr(cli_module, 'load_mcp_runtime_spec', lambda **_kwargs: _runtime_spec())
    monkeypatch.setattr(cli_module, 'resolve_mcp_python', lambda *_args, **_kwargs: 'python')
    monkeypatch.setattr(
        cli_module,
        'run_command',
        lambda *_args, **_kwargs: subprocess.CompletedProcess(['python'], 0, 'Python 3.12', ''),
    )
    monkeypatch.setattr(cli_module, 'find_executable', lambda name: f'/bin/{name}')
    monkeypatch.setattr(cli_module, 'load_template_text', lambda: '{"mcpServers":{}}')
    monkeypatch.setattr(cli_module, '_resolve_shared_overlay', lambda *_args, **_kwargs: {})
    monkeypatch.setattr(
        cli_module,
        'resolve_clients',
        lambda *_args, **_kwargs: [
            {'key': 'junie', 'config_path': str(config_parent / 'mcp.json')},
        ],
    )
    assert cli_module.doctor(None, repo_root_path=str(tmp_path), json_output=True) == 0


def test_doctor_strict_fails_when_optional_check_is_missing(monkeypatch, tmp_path):
    config_parent = tmp_path / '.junie' / 'mcp'
    config_parent.mkdir(parents=True)
    monkeypatch.setattr(cli_module, 'apply_cli_options', lambda *args, **kwargs: None)
    monkeypatch.setattr(cli_module, 'resolve_repo_root', lambda *_args: tmp_path)
    monkeypatch.setattr(cli_module, 'load_mcp_runtime_spec', lambda **_kwargs: _runtime_spec())
    monkeypatch.setattr(cli_module, 'resolve_mcp_python', lambda *_args, **_kwargs: 'python')
    monkeypatch.setattr(
        cli_module,
        'run_command',
        lambda *_args, **_kwargs: subprocess.CompletedProcess(['python'], 0, 'Python 3.12', ''),
    )
    monkeypatch.setattr(
        cli_module,
        'find_executable',
        lambda name: None if name == 'docker' else f'/bin/{name}',
    )
    monkeypatch.setattr(cli_module, 'load_template_text', lambda: '{"mcpServers":{}}')
    monkeypatch.setattr(cli_module, '_resolve_shared_overlay', lambda *_args, **_kwargs: {})
    monkeypatch.setattr(
        cli_module,
        'resolve_clients',
        lambda *_args, **_kwargs: [
            {'key': 'junie', 'config_path': str(config_parent / 'mcp.json')},
        ],
    )
    assert cli_module.doctor(None, repo_root_path=str(tmp_path), json_output=True, strict=True) == 1
