"""Tests for di_effect_tooling.mcp.runtime.spec."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.exceptions.config import ConfigError
from di_effect_tooling.mcp.runtime.spec import McpRuntimeSpec
from di_effect_tooling.mcp.runtime.spec import resolve_runtime_config_path

# ============================================================================
# Tests
# ============================================================================


def test_runtime_spec_parses_smoke_tool_calls_from_mapping():
    spec = McpRuntimeSpec.from_mapping(
        {
            'mcp_version': 'mcp>=1.0.0',
            'default_timeout': 20,
            'repo_packages': ['di-effect-tooling'],
            'runtime_import_checks': [],
            'runtime_attr_checks': [],
            'default_server_names': ['di-effect-ssot'],
            'smoke_tool_calls': [
                {'server': 'x', 'tool': 'health_ping'},
                {'server': 'y', 'tool': 'health_ping', 'args': {'verbose': True}},
            ],
        }
    )
    assert spec.smoke_tool_calls == (
        ('x', 'health_ping', None),
        ('y', 'health_ping', {'verbose': True}),
    )


def test_runtime_spec_rejects_unknown_key():
    try:
        McpRuntimeSpec.from_mapping({'mcp_version': 'mcp>=1.0.0', 'unexpected': 1})
    except ConfigError as exc:
        assert 'Unknown MCP runtime config key' in str(exc)
    else:
        raise AssertionError('expected ConfigError')


def test_runtime_spec_rejects_missing_required_key():
    try:
        McpRuntimeSpec.from_mapping(
            {
                'mcp_version': 'mcp>=1.0.0',
                'repo_packages': ['di-effect-tooling'],
                'runtime_import_checks': [],
                'runtime_attr_checks': [],
                'default_server_names': ['di-effect-ssot'],
                'smoke_tool_calls': [],
            }
        )
    except ConfigError as exc:
        assert 'Missing MCP runtime config key' in str(exc)
    else:
        raise AssertionError('expected ConfigError')


def test_runtime_spec_rejects_smoke_tool_call_args_when_not_mapping():
    try:
        McpRuntimeSpec.from_mapping(
            {
                'mcp_version': 'mcp>=1.0.0',
                'default_timeout': 20,
                'repo_packages': ['di-effect-tooling'],
                'runtime_import_checks': [],
                'runtime_attr_checks': [],
                'default_server_names': ['di-effect-ssot'],
                'smoke_tool_calls': [{'server': 'x', 'tool': 'health_ping', 'args': None}],
            }
        )
    except ConfigError as exc:
        assert 'Expected mapping args in smoke_tool_calls' in str(exc)
    else:
        raise AssertionError('expected ConfigError')


def test_resolve_runtime_config_path_rejects_empty_env(monkeypatch):
    monkeypatch.setenv('DI_EFFECT_MCP_RUNTIME_CONFIG', '   ')
    try:
        resolve_runtime_config_path()
    except ConfigError as exc:
        assert 'Empty MCP runtime config path override' in str(exc)
    else:
        raise AssertionError('expected ConfigError')
