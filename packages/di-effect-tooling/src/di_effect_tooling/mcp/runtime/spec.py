"""MCP runtime config helpers.

Responsibility: Load and validate MCP runtime configuration.
Usage: Call load_mcp_runtime_spec for runtime defaults and overrides.
Boundary: Config IO only; no process execution.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from typing import Dict
from typing import Mapping
from typing import Optional
from typing import Tuple
from typing import Union
from typing import cast

from di_effect_core.exceptions.config import ConfigError
from di_effect_stdlib.config.loaders.files import parse_toml_mapping
from di_effect_tooling.config.files import load_config_mapping
from di_effect_tooling.config.files import resolve_config_path
from di_effect_tooling.mcp.runtime.pkgdata_access import read_mcp_pkgdata_text
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'DEFAULT_RUNTIME_CONFIG_ENV',
    'DEFAULT_RUNTIME_CONFIG_REL',
    'McpHostCommandPolicy',
    'McpRuntimeSpec',
    'load_mcp_runtime_spec',
    'load_runtime_overrides',
    'resolve_runtime_config_path',
]

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_RUNTIME_CONFIG_ENV = 'DI_EFFECT_MCP_RUNTIME_CONFIG'
DEFAULT_RUNTIME_CONFIG_REL = Path('.config') / 'tooling' / 'mcp' / 'runtime.toml'
_RESOURCE_NAME = 'runtime.toml'
_EXPECTED_KEYS = (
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
_CHECK_TUPLE_LEN_ATTR = 3
_CHECK_TUPLE_LEN_IMPORT = 2
_HOST_COMMAND_POLICY_KEYS = (
    'wrapper_commands',
    'windows_wrapper_suffix',
    'windows_preserve_suffixes',
    'posix_strip_suffixes',
)
_MERGE_MAPPING_KEYS = frozenset(('host_command_policy',))

# ============================================================================
# Public API
# ============================================================================


class McpHostCommandPolicy(object):
    """Host-specific MCP launcher normalization policy."""

    __slots__ = (
        'posix_strip_suffixes',
        'windows_preserve_suffixes',
        'windows_wrapper_suffix',
        'wrapper_commands',
    )

    def __init__(
        self,
        *,
        wrapper_commands: Tuple[str, ...],
        windows_wrapper_suffix: str,
        windows_preserve_suffixes: Tuple[str, ...],
        posix_strip_suffixes: Tuple[str, ...],
    ) -> None:
        """Initialize the host launcher policy.

        Args:
            wrapper_commands (Tuple[str, ...]): Commands treated as managed wrappers.
            windows_wrapper_suffix (str): Suffix appended for Windows wrapper commands.
            windows_preserve_suffixes (Tuple[str, ...]): Suffixes preserved on Windows.
            posix_strip_suffixes (Tuple[str, ...]): Suffixes stripped from managed POSIX wrappers.
        """
        self.wrapper_commands = wrapper_commands
        self.windows_wrapper_suffix = windows_wrapper_suffix
        self.windows_preserve_suffixes = windows_preserve_suffixes
        self.posix_strip_suffixes = posix_strip_suffixes

    @classmethod
    def from_mapping(cls, mapping: Mapping[str, object]) -> 'McpHostCommandPolicy':
        """Build a host launcher policy from a config mapping.

        Args:
            mapping (Mapping[str, object]): Host command policy mapping.

        Returns:
            McpHostCommandPolicy: Parsed host launcher policy.
        """
        _validate_mapping_keys(mapping, _HOST_COMMAND_POLICY_KEYS, context='host_command_policy')
        return cls(
            wrapper_commands=_normalize_lower_str_list(
                _require_mapping_key(mapping, 'wrapper_commands'),
                'host_command_policy.wrapper_commands',
            ),
            windows_wrapper_suffix=_normalize_suffix(
                _require_mapping_key(mapping, 'windows_wrapper_suffix'),
                'host_command_policy.windows_wrapper_suffix',
            ),
            windows_preserve_suffixes=_normalize_suffix_list(
                _require_mapping_key(mapping, 'windows_preserve_suffixes'),
                'host_command_policy.windows_preserve_suffixes',
            ),
            posix_strip_suffixes=_normalize_suffix_list(
                _require_mapping_key(mapping, 'posix_strip_suffixes'),
                'host_command_policy.posix_strip_suffixes',
            ),
        )

    def to_mapping(self) -> Dict[str, object]:
        """Return a mapping view of the host launcher policy.

        Returns:
            Dict[str, object]: Serializable host launcher policy mapping.
        """
        return {
            'wrapper_commands': list(self.wrapper_commands),
            'windows_wrapper_suffix': self.windows_wrapper_suffix,
            'windows_preserve_suffixes': list(self.windows_preserve_suffixes),
            'posix_strip_suffixes': list(self.posix_strip_suffixes),
        }


class McpRuntimeSpec(object):
    """Runtime configuration for MCP tooling."""

    __slots__ = (
        'default_server_names',
        'default_timeout',
        'doctor_optional_executables',
        'host_command_policy',
        'mcp_version',
        'repo_packages',
        'runtime_attr_checks',
        'runtime_import_checks',
        'smoke_tool_calls',
    )

    def __init__(
        self,
        *,
        mcp_version: str,
        repo_packages: Tuple[str, ...],
        runtime_import_checks: Tuple[Tuple[str, str], ...],
        runtime_attr_checks: Tuple[Tuple[str, str, str], ...],
        default_server_names: Tuple[str, ...],
        default_timeout: int,
        doctor_optional_executables: Tuple[str, ...],
        host_command_policy: McpHostCommandPolicy,
        smoke_tool_calls: Tuple[Tuple[str, str, Optional[Dict[str, object]]], ...],
    ) -> None:
        """Initialize the MCP runtime spec.

        Args:
            mcp_version (str): MCP package version requirement.
            repo_packages (Tuple[str, ...]): Repo package names to install.
            runtime_import_checks (Tuple[Tuple[str, str], ...]): Import checks.
            runtime_attr_checks (Tuple[Tuple[str, str, str], ...]): Attribute checks.
            default_server_names (Tuple[str, ...]): Default server names.
            default_timeout (int): Default timeout (seconds).
            doctor_optional_executables (Tuple[str, ...]): Optional doctor-only executables.
            host_command_policy (McpHostCommandPolicy): Host launcher normalization policy.
            smoke_tool_calls (Tuple[Tuple[str, str, Optional[Dict[str, object]]], ...]): Tool
                probes for smoke checks (server, tool, args).
        """
        self.mcp_version = mcp_version
        self.repo_packages = repo_packages
        self.runtime_import_checks = runtime_import_checks
        self.runtime_attr_checks = runtime_attr_checks
        self.default_server_names = default_server_names
        self.default_timeout = default_timeout
        self.doctor_optional_executables = doctor_optional_executables
        self.host_command_policy = host_command_policy
        self.smoke_tool_calls = smoke_tool_calls

    @classmethod
    def from_mapping(cls, mapping: Mapping[str, object]) -> 'McpRuntimeSpec':
        """Build a runtime spec from a config mapping.

        Args:
            mapping (Mapping[str, object]): Runtime spec mapping.

        Returns:
            McpRuntimeSpec: Parsed runtime spec.
        """
        _validate_keys(mapping)
        mcp_version = _require_str(_require_mapping_key(mapping, 'mcp_version'), 'mcp_version')
        default_timeout = _normalize_timeout(
            _require_mapping_key(mapping, 'default_timeout'),
            'default_timeout',
        )
        repo_packages = _normalize_str_list(
            _require_mapping_key(mapping, 'repo_packages'),
            'repo_packages',
        )
        default_server_names = _normalize_str_list(
            _require_mapping_key(mapping, 'default_server_names'),
            'default_server_names',
        )
        doctor_optional_executables = _normalize_lower_str_list(
            _require_mapping_key(mapping, 'doctor_optional_executables'),
            'doctor_optional_executables',
        )
        runtime_import_checks = _normalize_import_checks(
            _require_mapping_key(mapping, 'runtime_import_checks')
        )
        runtime_attr_checks = _normalize_attr_checks(
            _require_mapping_key(mapping, 'runtime_attr_checks')
        )
        host_command_policy = _normalize_host_command_policy(
            _require_mapping_key(mapping, 'host_command_policy')
        )
        smoke_tool_calls = _normalize_smoke_tool_calls(
            _require_mapping_key(mapping, 'smoke_tool_calls')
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
        """Return a mapping view of the runtime spec.

        Returns:
            Dict[str, object]: Runtime spec mapping.
        """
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


def resolve_runtime_config_path(
    path: Optional[Union[str, Path]] = None,
    *,
    root: Optional[Path] = None,
    env_key: str = DEFAULT_RUNTIME_CONFIG_ENV,
    default_rel: Path = DEFAULT_RUNTIME_CONFIG_REL,
) -> Optional[Path]:
    """Resolve the MCP runtime config path when present.

    Args:
        path (Optional[Union[str, Path]]): Explicit config path override.
        root (Optional[Path]): Repository root override.
        env_key (str): Environment variable override key.
        default_rel (Path): Default relative config path.

    Returns:
        Optional[Path]: Resolved config path when present.

    Raises:
        ConfigError: If the environment override is present but empty.
    """
    if path is not None:
        return resolve_config_path(path, base=root)
    env_raw = os.environ.get(env_key)
    if env_raw is not None:
        env_value = env_raw.strip()
        if not env_value:
            raise ConfigError('Empty MCP runtime config path override', key=env_key)
        return Path(env_value).expanduser().resolve()
    base = root or repo_root()
    candidate = (base / default_rel).resolve()
    if candidate.exists():
        return candidate
    return None


def load_runtime_overrides(
    path: Optional[Union[str, Path]] = None,
    *,
    root: Optional[Path] = None,
) -> Dict[str, object]:
    """Load runtime overrides from a config file when available.

    Args:
        path (Optional[Union[str, Path]]): Explicit config path override.
        root (Optional[Path]): Repository root override.

    Returns:
        Dict[str, object]: Runtime overrides mapping.
    """
    resolved = resolve_runtime_config_path(path, root=root)
    if resolved is None:
        return {}
    return load_config_mapping(resolved, section=None, base=root)


def load_mcp_runtime_spec(
    path: Optional[Union[str, Path]] = None,
    *,
    root: Optional[Path] = None,
) -> McpRuntimeSpec:
    """Load and merge the MCP runtime spec.

    Args:
        path (Optional[Union[str, Path]]): Explicit config path override.
        root (Optional[Path]): Repository root override.

    Returns:
        McpRuntimeSpec: Resolved runtime spec.
    """
    base = _load_base_spec()
    overrides = load_runtime_overrides(path, root=root)
    merged = _merge_spec(base, overrides)
    return McpRuntimeSpec.from_mapping(merged)


# ============================================================================
# Private Helpers
# ============================================================================


def _load_base_spec() -> Dict[str, object]:
    """Load the packaged MCP runtime defaults.

    Returns:
        Dict[str, object]: Runtime defaults mapping.

    Raises:
        ConfigError: If the runtime defaults are not a mapping.
    """
    data = _load_resource_mapping(_RESOURCE_NAME)
    if not isinstance(data, Mapping):
        raise ConfigError('MCP runtime config must be a mapping')
    return dict(data)


def _load_resource_mapping(name: str) -> Mapping[str, object]:
    """Load a TOML resource mapping from package data.

    Args:
        name (str): Resource filename.

    Returns:
        Mapping[str, object]: Parsed TOML mapping.

    Raises:
        ConfigError: If the resource payload is not a mapping.
        FileNotFoundError: If the resource file cannot be found.
    """
    text = read_mcp_pkgdata_text(
        name,
        required=True,
        missing_prefix='Missing MCP runtime resource',
    )
    if text is None:
        message = 'Missing MCP runtime resource: {0}'.format(name)
        raise FileNotFoundError(message)
    try:
        return parse_toml_mapping(text)
    except TypeError as exc:
        raise ConfigError('MCP runtime resource must be a mapping', key=name) from exc


def _merge_spec(base: Mapping[str, object], overrides: Mapping[str, object]) -> Dict[str, object]:
    """Merge override values into a base spec mapping.

    Args:
        base (Mapping[str, object]): Base spec mapping.
        overrides (Mapping[str, object]): Override mapping.

    Returns:
        Dict[str, object]: Merged spec mapping.
    """
    if not overrides:
        return dict(base)
    merged = dict(base)
    for key, value in overrides.items():
        if key in _MERGE_MAPPING_KEYS:
            merged[key] = _merge_mapping_value(merged.get(key), value)
            continue
        merged[key] = value
    return merged


def _validate_keys(mapping: Mapping[str, object]) -> None:
    """Validate expected keys in a runtime spec mapping.

    Args:
        mapping (Mapping[str, object]): Runtime spec mapping.
    """
    _validate_mapping_keys(mapping, _EXPECTED_KEYS, context='MCP runtime config')


def _require_mapping_key(mapping: Mapping[str, object], key: str) -> object:
    """Return required mapping value.

    Args:
        mapping (Mapping[str, object]): Source mapping.
        key (str): Required key.

    Returns:
        object: Raw value stored at ``key``.

    Raises:
        ConfigError: If key is absent.
    """
    if key not in mapping:
        raise ConfigError('Missing MCP runtime config key', key=key)
    return mapping[key]


def _validate_mapping_keys(
    mapping: Mapping[str, object],
    expected_keys: Tuple[str, ...],
    *,
    context: str,
) -> None:
    """Validate expected keys in a config mapping.

    Args:
        mapping (Mapping[str, object]): Config mapping to validate.
        expected_keys (Tuple[str, ...]): Allowed keys for the mapping.
        context (str): Human-readable config context for error messages.

    Raises:
        ConfigError: If the mapping contains unknown keys or misses required keys.
    """
    unknown_message = 'Unknown {0} key'.format(context)
    missing_message = 'Missing {0} key'.format(context)
    for key in mapping:
        if key not in expected_keys:
            raise ConfigError(unknown_message, key=key)
    for key in expected_keys:
        if key not in mapping:
            raise ConfigError(missing_message, key=key)


def _merge_mapping_value(base_value: object, override_value: object) -> Dict[str, object]:
    """Merge one nested mapping override onto a base mapping.

    Args:
        base_value (object): Base mapping candidate.
        override_value (object): Override mapping candidate.

    Returns:
        Dict[str, object]: Merged mapping payload.

    Raises:
        ConfigError: If either input is not a mapping.
    """
    if not isinstance(base_value, Mapping) or not isinstance(override_value, Mapping):
        raise ConfigError('Expected mapping override for MCP runtime config')
    merged = dict(base_value)
    for key, value in override_value.items():
        merged[key] = value
    return merged


def _require_str(value: object, key: str) -> str:
    """Require a non-empty string.

    Args:
        value (object): Raw value to validate.
        key (str): Mapping key for error context.

    Returns:
        str: Validated string value.

    Raises:
        ConfigError: If the value is missing or invalid.
    """
    if not isinstance(value, str) or not value.strip():
        raise ConfigError('Expected non-empty string', key=key)
    return value


def _normalize_timeout(value: object, key: str) -> int:
    """Normalize a timeout setting.

    Args:
        value (object): Raw timeout value.
        key (str): Mapping key for error context.

    Returns:
        int: Validated timeout value.

    Raises:
        ConfigError: If the timeout is invalid.
    """
    if isinstance(value, bool) or not isinstance(value, int):
        raise ConfigError('Expected integer timeout', key=key)
    if value <= 0:
        raise ConfigError('Timeout must be positive', key=key)
    return value


def _normalize_str_list(value: object, key: str) -> Tuple[str, ...]:
    """Normalize a list of strings.

    Args:
        value (object): Raw list value.
        key (str): Mapping key for error context.

    Returns:
        Tuple[str, ...]: Normalized list.

    Raises:
        ConfigError: If the list is missing or invalid.
    """
    if not isinstance(value, list):
        raise ConfigError('Expected list of strings', key=key)
    items = []
    for item in value:
        if not isinstance(item, str) or not item.strip():
            raise ConfigError('Expected list of strings', key=key)
        items.append(item)
    return tuple(items)


def _normalize_lower_str_list(value: object, key: str) -> Tuple[str, ...]:
    """Normalize a string list into lowercase canonical values.

    Args:
        value (object): Raw list value.
        key (str): Mapping key for error context.

    Returns:
        Tuple[str, ...]: Lowercase normalized string values.
    """
    return tuple(item.lower() for item in _normalize_str_list(value, key))


def _normalize_suffix(value: object, key: str) -> str:
    """Normalize one executable suffix.

    Args:
        value (object): Raw suffix value.
        key (str): Mapping key for error context.

    Returns:
        str: Dot-prefixed lowercase suffix.

    Raises:
        ConfigError: If the suffix is empty or not dot-prefixed.
    """
    suffix = _require_str(value, key).lower()
    if not suffix.startswith('.'):
        raise ConfigError('Expected dot-prefixed suffix', key=key)
    return suffix


def _normalize_suffix_list(value: object, key: str) -> Tuple[str, ...]:
    """Normalize a list of executable suffixes.

    Args:
        value (object): Raw suffix list value.
        key (str): Mapping key for error context.

    Returns:
        Tuple[str, ...]: Normalized executable suffixes.

    Raises:
        ConfigError: If the suffix list is invalid.
    """
    if not isinstance(value, list):
        raise ConfigError('Expected list of suffixes', key=key)
    suffixes = []
    for item in value:
        suffixes.append(_normalize_suffix(item, key))
    return tuple(suffixes)


def _normalize_host_command_policy(value: object) -> McpHostCommandPolicy:
    """Normalize host launcher policy mapping.

    Args:
        value (object): Raw host command policy payload.

    Returns:
        McpHostCommandPolicy: Parsed host launcher policy.

    Raises:
        ConfigError: If the payload is not a mapping.
    """
    if not isinstance(value, Mapping):
        raise ConfigError('Expected host_command_policy mapping', key='host_command_policy')
    policy_mapping = cast(Mapping[str, object], value)
    return McpHostCommandPolicy.from_mapping(policy_mapping)


def _normalize_import_checks(value: object) -> Tuple[Tuple[str, str], ...]:
    """Normalize runtime import checks.

    Args:
        value (object): Raw runtime_import_checks value.

    Returns:
        Tuple[Tuple[str, str], ...]: Normalized import checks.

    Raises:
        ConfigError: If the import checks are invalid.
    """
    if not isinstance(value, list):
        raise ConfigError('Expected runtime_import_checks list', key='runtime_import_checks')
    checks = []
    for entry in value:
        module, spec = _normalize_check_mapping(entry, expect_attr=False)
        checks.append((module, spec))
    return tuple(checks)


def _normalize_attr_checks(value: object) -> Tuple[Tuple[str, str, str], ...]:
    """Normalize runtime attribute checks.

    Args:
        value (object): Raw runtime_attr_checks value.

    Returns:
        Tuple[Tuple[str, str, str], ...]: Normalized attribute checks.

    Raises:
        ConfigError: If the attribute checks are invalid.
    """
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
    """Normalize a single runtime check entry.

    Args:
        entry (object): Raw runtime check entry.
        expect_attr (bool): Whether an attribute is required.

    Returns:
        Tuple[str, ...]: Normalized check tuple.

    Raises:
        ConfigError: If the entry is invalid.
    """
    if isinstance(entry, (list, tuple)):
        if expect_attr:
            if len(entry) != _CHECK_TUPLE_LEN_ATTR:
                raise ConfigError('Expected (module, attr, spec) tuple')
            module, attr, spec = entry
        else:
            if len(entry) != _CHECK_TUPLE_LEN_IMPORT:
                raise ConfigError('Expected (module, spec) tuple')
            module, spec = entry
            attr = None
    elif isinstance(entry, Mapping):
        entry_mapping = cast(Mapping[str, object], entry)
        module = _require_mapping_key(entry_mapping, 'module')
        spec = _require_mapping_key(entry_mapping, 'spec')
        attr = _require_mapping_key(entry_mapping, 'attr') if expect_attr else None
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
    """Normalize smoke tool-call configuration.

    Args:
        value (object): Raw smoke_tool_calls value.

    Returns:
        Tuple[Tuple[str, str, Optional[Dict[str, object]]], ...]: Normalized calls.

    Raises:
        ConfigError: If entries are invalid.
    """
    if not isinstance(value, list):
        raise ConfigError('Expected smoke_tool_calls list', key='smoke_tool_calls')
    calls = []
    for entry in value:
        if not isinstance(entry, Mapping):
            raise ConfigError('Expected smoke_tool_calls mapping entries')
        entry_mapping = cast(Mapping[str, object], entry)
        server = _require_str(
            _require_mapping_key(entry_mapping, 'server'),
            'smoke_tool_calls.server',
        )
        tool = _require_str(
            _require_mapping_key(entry_mapping, 'tool'),
            'smoke_tool_calls.tool',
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
