"""Tests for di_effect_tooling.mcp.runtime.smoke."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.mcp.runtime.smoke import _expand_env_value
from di_effect_tooling.mcp.runtime.smoke import _normalize_argv
from di_effect_tooling.mcp.runtime.smoke import _normalize_env
from di_effect_tooling.mcp.runtime.smoke import _resolve_tool_calls
from di_effect_tooling.mcp.runtime.spec import McpRuntimeSpec

# ============================================================================
# Tests
# ============================================================================


def test_expand_env_value_supports_multiple_placeholder_styles(monkeypatch):
    monkeypatch.setenv('MCP_TOKEN', 'abc123')
    rendered = _expand_env_value('${MCP_TOKEN}|$MCP_TOKEN|%MCP_TOKEN%|${MISSING}')
    assert rendered == 'abc123|abc123|abc123|${MISSING}'


def test_normalize_env_expands_placeholders(monkeypatch):
    monkeypatch.setenv('MCP_TOKEN', 'secret')
    env = _normalize_env({'TOKEN': '${MCP_TOKEN}', 'EMPTY': None})
    assert env == {'TOKEN': 'secret'}


def test_normalize_argv_expands_placeholders(monkeypatch):
    monkeypatch.setenv('MCP_URL', 'http://localhost:8081/mcp')
    argv = _normalize_argv(['mcp-remote', '${MCP_URL}', '--header', 'X:${MISSING}'])
    assert argv == ['mcp-remote', 'http://localhost:8081/mcp', '--header', 'X:${MISSING}']


def test_resolve_tool_calls_applies_runtime_override():
    spec = McpRuntimeSpec(
        mcp_version='mcp>=1.0.0',
        repo_packages=(),
        runtime_import_checks=(),
        runtime_attr_checks=(),
        default_server_names=(),
        default_timeout=20,
        doctor_optional_executables=('docker',),
        host_command_policy=McpRuntimeSpec.from_mapping(
            {
                'mcp_version': 'mcp>=1.0.0',
                'repo_packages': [],
                'runtime_import_checks': [],
                'runtime_attr_checks': [],
                'default_server_names': [],
                'default_timeout': 20,
                'doctor_optional_executables': ['docker'],
                'host_command_policy': {
                    'wrapper_commands': ['bunx', 'npx', 'npm', 'pnpm', 'yarn', 'yarnpkg'],
                    'windows_wrapper_suffix': '.cmd',
                    'windows_preserve_suffixes': ['.bat', '.cmd', '.com', '.exe', '.ps1'],
                    'posix_strip_suffixes': ['.bat', '.cmd'],
                },
                'smoke_tool_calls': [],
            }
        ).host_command_policy,
        smoke_tool_calls=(('di-effect-ssot', 'custom_ping', {'quick': True}),),
    )
    calls = _resolve_tool_calls(spec)
    assert calls['di-effect-ssot'] == ('custom_ping', {'quick': True})
    assert calls['di-effect-runbook'][0] == 'runbook_get'
