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

from di_effect_compat.toml import tomllib
from di_effect_core.exceptions.config import ConfigError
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
    'smoke_tool_calls',
)
_CHECK_TUPLE_LEN_ATTR = 3
_CHECK_TUPLE_LEN_IMPORT = 2

# ============================================================================
# Public API
# ============================================================================


class McpRuntimeSpec(object):
    """Runtime configuration for MCP tooling."""

    __slots__ = (
        'default_server_names',
        'default_timeout',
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
            smoke_tool_calls (Tuple[Tuple[str, str, Optional[Dict[str, object]]], ...]): Tool
                probes for smoke checks (server, tool, args).
        """
        self.mcp_version = mcp_version
        self.repo_packages = repo_packages
        self.runtime_import_checks = runtime_import_checks
        self.runtime_attr_checks = runtime_attr_checks
        self.default_server_names = default_server_names
        self.default_timeout = default_timeout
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
        runtime_import_checks = _normalize_import_checks(
            _require_mapping_key(mapping, 'runtime_import_checks')
        )
        runtime_attr_checks = _normalize_attr_checks(
            _require_mapping_key(mapping, 'runtime_attr_checks')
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
    data = tomllib.loads(text)
    if not isinstance(data, dict):
        raise ConfigError('MCP runtime resource must be a mapping', key=name)
    return cast(Mapping[str, object], data)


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
        merged[key] = value
    return merged


def _validate_keys(mapping: Mapping[str, object]) -> None:
    """Validate expected keys in a runtime spec mapping.

    Args:
        mapping (Mapping[str, object]): Runtime spec mapping.

    Raises:
        ConfigError: If expected keys are missing or unexpected keys are present.
    """
    for key in mapping:
        if key not in _EXPECTED_KEYS:
            raise ConfigError('Unknown MCP runtime config key', key=key)
    for key in _EXPECTED_KEYS:
        if key not in mapping:
            raise ConfigError('Missing MCP runtime config key', key=key)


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
        module = _require_mapping_key(entry, 'module')
        spec = _require_mapping_key(entry, 'spec')
        attr = _require_mapping_key(entry, 'attr') if expect_attr else None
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
        server = _require_str(_require_mapping_key(entry, 'server'), 'smoke_tool_calls.server')
        tool = _require_str(_require_mapping_key(entry, 'tool'), 'smoke_tool_calls.tool')
        if 'args' not in entry:
            args = None
        else:
            raw_args = entry['args']
            if not isinstance(raw_args, Mapping):
                raise ConfigError(
                    'Expected mapping args in smoke_tool_calls', key='smoke_tool_calls'
                )
            args = dict(raw_args)
        calls.append((server, tool, args))
    return tuple(calls)
