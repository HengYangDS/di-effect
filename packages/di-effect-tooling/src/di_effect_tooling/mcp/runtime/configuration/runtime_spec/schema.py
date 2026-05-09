"""MCP runtime-spec schema.

Responsibility: define runtime-spec schema constants and normalize runtime-spec payloads.
Usage: import from runtime-spec state, loading, and focused tests.
Boundary: mapping normalization only; no config file IO.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Mapping
from typing import Optional
from typing import Tuple
from typing import cast

from di_effect_core.exceptions.configuration.config import ConfigError
from di_effect_tooling.mcp.runtime.configuration.schema.requirements import require_mapping_key
from di_effect_tooling.mcp.runtime.configuration.schema.requirements import require_non_empty_str
from di_effect_tooling.mcp.runtime.configuration.schema.validation import validate_mapping_keys

# ============================================================================
# Types and Constants
# ============================================================================

EXPECTED_KEYS = (
    'mcp_version',
    'repo_packages',
    'runtime_import_checks',
    'runtime_attr_checks',
    'default_server_names',
    'default_timeout',
    'doctor_optional_executables',
    'host_command_policy',
    'smoke_tool_calls',
)
CHECK_TUPLE_LEN_ATTR = 3
CHECK_TUPLE_LEN_IMPORT = 2
HOST_COMMAND_POLICY_KEYS = (
    'wrapper_commands',
    'windows_wrapper_suffix',
    'windows_preserve_suffixes',
    'posix_strip_suffixes',
)
MERGE_MAPPING_KEYS = frozenset(('host_command_policy',))

# ============================================================================
# Private Helpers
# ============================================================================


def _validate_keys(mapping: Mapping[str, object]) -> None:
    validate_mapping_keys(mapping, EXPECTED_KEYS, context='MCP runtime config')


def _merge_mapping_value(base_value: object, override_value: object) -> Dict[str, object]:
    if not isinstance(base_value, Mapping) or not isinstance(override_value, Mapping):
        raise ConfigError('Expected mapping override for MCP runtime config')
    merged = dict(base_value)
    for key, value in override_value.items():
        merged[key] = value
    return merged


def _merge_spec(base: Mapping[str, object], overrides: Mapping[str, object]) -> Dict[str, object]:
    if not overrides:
        return dict(base)
    merged = dict(base)
    for key, value in overrides.items():
        if key in MERGE_MAPPING_KEYS:
            merged[key] = _merge_mapping_value(merged.get(key), value)
            continue
        merged[key] = value
    return merged


def _normalize_timeout(value: object, key: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ConfigError('Expected integer timeout', key=key)
    if value <= 0:
        raise ConfigError('Timeout must be positive', key=key)
    return value


def _normalize_suffix(value: object, key: str) -> str:
    suffix = require_non_empty_str(value, key=key).lower()
    if not suffix.startswith('.'):
        raise ConfigError('Expected dot-prefixed suffix', key=key)
    return suffix


def _normalize_suffix_list(value: object, key: str) -> Tuple[str, ...]:
    if not isinstance(value, list):
        raise ConfigError('Expected list of suffixes', key=key)
    suffixes = []
    for item in value:
        suffixes.append(_normalize_suffix(item, key))
    return tuple(suffixes)


def _normalize_import_checks(value: object) -> Tuple[Tuple[str, str], ...]:
    if not isinstance(value, list):
        raise ConfigError('Expected runtime_import_checks list', key='runtime_import_checks')
    checks = []
    for entry in value:
        module, spec = _normalize_check_mapping(entry, expect_attr=False)
        checks.append((module, spec))
    return tuple(checks)


def _normalize_attr_checks(value: object) -> Tuple[Tuple[str, str, str], ...]:
    if not isinstance(value, list):
        raise ConfigError('Expected runtime_attr_checks list', key='runtime_attr_checks')
    checks = []
    for entry in value:
        module, spec, attr = _normalize_check_mapping(entry, expect_attr=True)
        checks.append((module, attr, spec))
    return tuple(checks)


def _normalize_check_mapping(
    entry: object,
    *,
    expect_attr: bool,
) -> Tuple[str, ...]:
    if isinstance(entry, (list, tuple)):
        if expect_attr:
            if len(entry) != CHECK_TUPLE_LEN_ATTR:
                raise ConfigError('Expected (module, attr, spec) tuple')
            module, attr, spec = entry
        else:
            if len(entry) != CHECK_TUPLE_LEN_IMPORT:
                raise ConfigError('Expected (module, spec) tuple')
            module, spec = entry
            attr = None
    elif isinstance(entry, Mapping):
        entry_mapping = cast(Mapping[str, object], entry)
        module = require_mapping_key(entry_mapping, 'module', context='MCP runtime config')
        spec = require_mapping_key(entry_mapping, 'spec', context='MCP runtime config')
        attr = (
            require_mapping_key(entry_mapping, 'attr', context='MCP runtime config')
            if expect_attr
            else None
        )
    else:
        raise ConfigError('Expected runtime check mapping')
    if not isinstance(module, str) or not module.strip():
        raise ConfigError('Invalid module name in runtime check')
    if not isinstance(spec, str) or not spec.strip():
        raise ConfigError('Invalid spec in runtime check')
    if expect_attr and (not isinstance(attr, str) or not attr.strip()):
        raise ConfigError('Invalid attr in runtime check')
    if expect_attr:
        return module, spec, cast(str, attr)
    return module, spec


def _normalize_smoke_tool_calls(
    value: object,
) -> Tuple[Tuple[str, str, Optional[Dict[str, object]]], ...]:
    if not isinstance(value, list):
        raise ConfigError('Expected smoke_tool_calls list', key='smoke_tool_calls')
    calls = []
    for entry in value:
        if not isinstance(entry, Mapping):
            raise ConfigError('Expected smoke_tool_calls mapping entries')
        entry_mapping = cast(Mapping[str, object], entry)
        server = require_non_empty_str(
            require_mapping_key(entry_mapping, 'server', context='MCP runtime config'),
            key='smoke_tool_calls.server',
        )
        tool = require_non_empty_str(
            require_mapping_key(entry_mapping, 'tool', context='MCP runtime config'),
            key='smoke_tool_calls.tool',
        )
        if 'args' not in entry_mapping:
            args = None
        else:
            raw_args = entry_mapping['args']
            if not isinstance(raw_args, Mapping):
                raise ConfigError(
                    'Expected mapping args in smoke_tool_calls', key='smoke_tool_calls'
                )
            args = dict(cast(Mapping[str, object], raw_args))
        calls.append((server, tool, args))
    return tuple(calls)
