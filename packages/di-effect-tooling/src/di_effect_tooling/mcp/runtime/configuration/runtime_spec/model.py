"""MCP runtime spec.

Responsibility: represent the normalized MCP runtime spec and host command policy payloads.
Usage: import from runtime loading, host-command normalization, and focused tests.
Boundary: runtime-spec state only; loading and schema validation live in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Mapping
from typing import Optional
from typing import Tuple
from typing import cast

from di_effect_compat.runtime.attrs import frozen
from di_effect_core.exceptions.configuration.config import ConfigError
from di_effect_tooling.mcp.runtime.configuration.runtime_spec.schema import HOST_COMMAND_POLICY_KEYS
from di_effect_tooling.mcp.runtime.configuration.runtime_spec.schema import _normalize_attr_checks
from di_effect_tooling.mcp.runtime.configuration.runtime_spec.schema import _normalize_import_checks
from di_effect_tooling.mcp.runtime.configuration.runtime_spec.schema import (
    _normalize_smoke_tool_calls,
)
from di_effect_tooling.mcp.runtime.configuration.runtime_spec.schema import _normalize_suffix
from di_effect_tooling.mcp.runtime.configuration.runtime_spec.schema import _normalize_suffix_list
from di_effect_tooling.mcp.runtime.configuration.runtime_spec.schema import _normalize_timeout
from di_effect_tooling.mcp.runtime.configuration.runtime_spec.schema import _validate_keys
from di_effect_tooling.mcp.runtime.configuration.schema.normalization import normalize_str_tuple
from di_effect_tooling.mcp.runtime.configuration.schema.requirements import require_mapping_key
from di_effect_tooling.mcp.runtime.configuration.schema.requirements import require_non_empty_str
from di_effect_tooling.mcp.runtime.configuration.schema.validation import validate_mapping_keys

# ============================================================================
# Public API
# ============================================================================


@frozen
class McpHostCommandPolicy:
    """Host-specific MCP launcher normalization policy."""

    wrapper_commands: Tuple[str, ...]
    windows_wrapper_suffix: str
    windows_preserve_suffixes: Tuple[str, ...]
    posix_strip_suffixes: Tuple[str, ...]

    @classmethod
    def from_mapping(cls, mapping: Mapping[str, object]) -> 'McpHostCommandPolicy':
        """Build one host command policy from a strict mapping payload."""
        validate_mapping_keys(mapping, HOST_COMMAND_POLICY_KEYS, context='host_command_policy')
        return cls(
            wrapper_commands=normalize_str_tuple(
                require_mapping_key(mapping, 'wrapper_commands', context='host_command_policy'),
                key='host_command_policy.wrapper_commands',
                lower=True,
            ),
            windows_wrapper_suffix=_normalize_suffix(
                require_mapping_key(
                    mapping,
                    'windows_wrapper_suffix',
                    context='host_command_policy',
                ),
                'host_command_policy.windows_wrapper_suffix',
            ),
            windows_preserve_suffixes=_normalize_suffix_list(
                require_mapping_key(
                    mapping,
                    'windows_preserve_suffixes',
                    context='host_command_policy',
                ),
                'host_command_policy.windows_preserve_suffixes',
            ),
            posix_strip_suffixes=_normalize_suffix_list(
                require_mapping_key(
                    mapping,
                    'posix_strip_suffixes',
                    context='host_command_policy',
                ),
                'host_command_policy.posix_strip_suffixes',
            ),
        )

    def to_mapping(self) -> Dict[str, object]:
        """Return one JSON-friendly host command policy mapping."""
        return {
            'wrapper_commands': list(self.wrapper_commands),
            'windows_wrapper_suffix': self.windows_wrapper_suffix,
            'windows_preserve_suffixes': list(self.windows_preserve_suffixes),
            'posix_strip_suffixes': list(self.posix_strip_suffixes),
        }


@frozen
class McpRuntimeSpec:
    """Runtime configuration for MCP tooling."""

    mcp_version: str
    repo_packages: Tuple[str, ...]
    runtime_import_checks: Tuple[Tuple[str, str], ...]
    runtime_attr_checks: Tuple[Tuple[str, str, str], ...]
    default_server_names: Tuple[str, ...]
    default_timeout: int
    doctor_optional_executables: Tuple[str, ...]
    host_command_policy: McpHostCommandPolicy
    smoke_tool_calls: Tuple[Tuple[str, str, Optional[Dict[str, object]]], ...]

    @classmethod
    def from_mapping(cls, mapping: Mapping[str, object]) -> 'McpRuntimeSpec':
        """Build one runtime specification from a strict mapping payload."""
        _validate_keys(mapping)
        mcp_version = require_non_empty_str(
            require_mapping_key(mapping, 'mcp_version', context='MCP runtime config'),
            key='mcp_version',
        )
        default_timeout = _normalize_timeout(
            require_mapping_key(mapping, 'default_timeout', context='MCP runtime config'),
            'default_timeout',
        )
        repo_packages = normalize_str_tuple(
            require_mapping_key(mapping, 'repo_packages', context='MCP runtime config'),
            key='repo_packages',
        )
        default_server_names = normalize_str_tuple(
            require_mapping_key(mapping, 'default_server_names', context='MCP runtime config'),
            key='default_server_names',
        )
        doctor_optional_executables = normalize_str_tuple(
            require_mapping_key(
                mapping,
                'doctor_optional_executables',
                context='MCP runtime config',
            ),
            key='doctor_optional_executables',
            lower=True,
        )
        runtime_import_checks = _normalize_import_checks(
            require_mapping_key(mapping, 'runtime_import_checks', context='MCP runtime config')
        )
        runtime_attr_checks = _normalize_attr_checks(
            require_mapping_key(mapping, 'runtime_attr_checks', context='MCP runtime config')
        )
        host_command_policy = _normalize_host_command_policy(
            require_mapping_key(mapping, 'host_command_policy', context='MCP runtime config')
        )
        smoke_tool_calls = _normalize_smoke_tool_calls(
            require_mapping_key(mapping, 'smoke_tool_calls', context='MCP runtime config')
        )
        return cls(
            mcp_version=mcp_version,
            repo_packages=repo_packages,
            runtime_import_checks=runtime_import_checks,
            runtime_attr_checks=runtime_attr_checks,
            default_server_names=default_server_names,
            default_timeout=default_timeout,
            doctor_optional_executables=doctor_optional_executables,
            host_command_policy=host_command_policy,
            smoke_tool_calls=smoke_tool_calls,
        )

    def to_mapping(self) -> Dict[str, object]:
        """Return one JSON-friendly runtime specification mapping."""
        return {
            'mcp_version': self.mcp_version,
            'repo_packages': list(self.repo_packages),
            'runtime_import_checks': list(self.runtime_import_checks),
            'runtime_attr_checks': list(self.runtime_attr_checks),
            'default_server_names': list(self.default_server_names),
            'default_timeout': self.default_timeout,
            'doctor_optional_executables': list(self.doctor_optional_executables),
            'host_command_policy': self.host_command_policy.to_mapping(),
            'smoke_tool_calls': [
                {'server': server, 'tool': tool, 'args': args}
                for server, tool, args in self.smoke_tool_calls
            ],
        }


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_host_command_policy(value: object) -> McpHostCommandPolicy:
    if not isinstance(value, Mapping):
        raise ConfigError('Expected host_command_policy mapping', key='host_command_policy')
    return McpHostCommandPolicy.from_mapping(cast(Mapping[str, object], value))
