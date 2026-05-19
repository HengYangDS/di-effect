"""Tests for di_effect_tooling.mcp.runtime.configuration.runtime_spec."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

from di_effect_core.exceptions.configuration.config import ConfigError
from di_effect_tooling.mcp.runtime.configuration.runtime_spec.loading import load_mcp_runtime_spec
from di_effect_tooling.mcp.runtime.configuration.runtime_spec.loading import (
    resolve_runtime_config_path,
)
from di_effect_tooling.mcp.runtime.configuration.runtime_spec.model import McpRuntimeSpec
from tests._factories import repository_root


def _runtime_mapping() -> dict:
    return {
        'mcp_version': 'mcp>=1.0.0',
        'default_timeout': 20,
        'repo_packages': ['di-effect-tooling'],
        'runtime_import_checks': [],
        'runtime_attr_checks': [],
        'default_server_names': ['di-effect-ssot'],
        'doctor_optional_executables': ['docker'],
        'host_command_policy': {
            'wrapper_commands': ['bunx', 'npx', 'npm', 'pnpm', 'yarn', 'yarnpkg'],
            'windows_wrapper_suffix': '.cmd',
            'windows_preserve_suffixes': ['.bat', '.cmd', '.com', '.exe', '.ps1'],
            'posix_strip_suffixes': ['.bat', '.cmd'],
        },
        'smoke_tool_calls': [],
    }


# ============================================================================
# Tests
# ============================================================================


def test_runtime_spec_parses_smoke_tool_calls_from_mapping() -> None:
    mapping = _runtime_mapping()
    mapping['smoke_tool_calls'] = [
        {'server': 'x', 'tool': 'health_ping'},
        {'server': 'y', 'tool': 'health_ping', 'args': {'verbose': True}},
    ]
    spec = McpRuntimeSpec.from_mapping(mapping)
    assert spec.smoke_tool_calls == (
        ('x', 'health_ping', None),
        ('y', 'health_ping', {'verbose': True}),
    )
    assert spec.host_command_policy.windows_wrapper_suffix == '.cmd'


def test_runtime_spec_parses_host_command_policy_from_mapping() -> None:
    mapping = _runtime_mapping()
    mapping['host_command_policy'] = {
        'wrapper_commands': ['pnpm'],
        'windows_wrapper_suffix': '.bat',
        'windows_preserve_suffixes': ['.bat', '.exe'],
        'posix_strip_suffixes': ['.bat'],
    }

    spec = McpRuntimeSpec.from_mapping(mapping)

    assert spec.host_command_policy.wrapper_commands == ('pnpm',)
    assert spec.host_command_policy.windows_wrapper_suffix == '.bat'
    assert spec.host_command_policy.windows_preserve_suffixes == ('.bat', '.exe')
    assert spec.host_command_policy.posix_strip_suffixes == ('.bat',)


def test_runtime_spec_rejects_unknown_key() -> None:
    try:
        McpRuntimeSpec.from_mapping({'mcp_version': 'mcp>=1.0.0', 'unexpected': 1})
    except ConfigError as exc:
        assert 'Unknown MCP runtime config key' in str(exc)
    else:
        raise AssertionError('expected ConfigError')


def test_runtime_spec_rejects_missing_required_key() -> None:
    try:
        mapping = _runtime_mapping()
        del mapping['default_timeout']
        McpRuntimeSpec.from_mapping(mapping)
    except ConfigError as exc:
        assert 'Missing MCP runtime config key' in str(exc)
    else:
        raise AssertionError('expected ConfigError')


def test_runtime_spec_rejects_smoke_tool_call_args_when_not_mapping() -> None:
    try:
        mapping = _runtime_mapping()
        mapping['smoke_tool_calls'] = [{'server': 'x', 'tool': 'health_ping', 'args': None}]
        McpRuntimeSpec.from_mapping(mapping)
    except ConfigError as exc:
        assert 'Expected mapping args in smoke_tool_calls' in str(exc)
    else:
        raise AssertionError('expected ConfigError')


def test_runtime_spec_rejects_invalid_host_command_policy_suffix() -> None:
    try:
        mapping = _runtime_mapping()
        mapping['host_command_policy']['windows_wrapper_suffix'] = 'cmd'
        McpRuntimeSpec.from_mapping(mapping)
    except ConfigError as exc:
        assert 'Expected dot-prefixed suffix' in str(exc)
    else:
        raise AssertionError('expected ConfigError')


def test_load_runtime_spec_uses_self_contained_packaged_defaults(tmp_path: Path) -> None:
    spec = load_mcp_runtime_spec(root=tmp_path)

    assert spec.mcp_version == 'mcp>=1.27.0'
    assert spec.default_server_names == ()
    assert spec.repo_packages == ()
    assert spec.doctor_optional_executables == ('docker',)
    assert spec.host_command_policy.windows_wrapper_suffix == '.cmd'
    assert ('typer', '__version__', 'typer>=0.25.1') in spec.runtime_attr_checks


def test_load_runtime_spec_applies_repo_runtime_overrides() -> None:
    spec = load_mcp_runtime_spec(root=repository_root())

    assert spec.repo_packages == (
        'di-effect-foundation',
        'di-effect-core',
        'di-effect-stdlib',
        'di-effect-contracts',
        'di-effect-adapters',
        'di-effect-data',
        'di-effect-orchestration',
        'di-effect-tooling',
        'di-effect-cli',
    )


def test_resolve_runtime_config_path_rejects_empty_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv('DI_EFFECT_MCP_RUNTIME_CONFIG', '   ')
    try:
        resolve_runtime_config_path()
    except ConfigError as exc:
        assert 'Empty MCP runtime config path override' in str(exc)
    else:
        raise AssertionError('expected ConfigError')
