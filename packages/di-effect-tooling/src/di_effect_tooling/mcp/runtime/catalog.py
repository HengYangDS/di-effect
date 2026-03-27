"""MCP component catalog helpers.

Responsibility: Load and validate tracked MCP component ownership metadata.
Usage: Call ``load_mcp_catalog`` or ``load_catalog_mapping`` when component definitions are needed.
Boundary: Config parsing and validation only; no template rendering.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from typing import Dict
from typing import List
from typing import Mapping
from typing import Optional
from typing import Set
from typing import Tuple
from typing import Union
from typing import cast

from di_effect_core.exceptions.config import ConfigError
from di_effect_tooling.config.files import load_config_mapping
from di_effect_tooling.config.files import resolve_config_path
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'CATALOG_SCHEMA_VERSION',
    'DEFAULT_CATALOG_CONFIG_ENV',
    'DEFAULT_CATALOG_CONFIG_REL',
    'McpCatalog',
    'load_catalog_mapping',
    'load_mcp_catalog',
    'normalize_catalog_components',
    'resolve_catalog_config_path',
]

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_CATALOG_CONFIG_ENV = 'DI_EFFECT_MCP_CATALOG_CONFIG'
DEFAULT_CATALOG_CONFIG_REL = Path('.config') / 'tooling' / 'mcp' / 'catalog.toml'
CATALOG_SCHEMA_VERSION = 1

_TOP_LEVEL_KEYS = (
    'components',
    'schema_version',
)
_COMPONENT_KEYS = (
    'description',
    'exports',
    'required_env',
    'resource',
)
_EXPORT_KEYS = (
    'export_name',
    'replaces',
    'source_server',
)

# ============================================================================
# Public API
# ============================================================================


class McpCatalog(object):
    """Immutable MCP component catalog loaded from tracked config."""

    __slots__ = (
        'components',
        'schema_version',
    )

    def __init__(
        self,
        *,
        schema_version: int,
        components: Dict[str, Dict[str, object]],
    ) -> None:
        """Initialize the catalog with normalized structures.

        Args:
            schema_version (int): Input schema version.
            components (Dict[str, Dict[str, object]]): Input components.
        """
        self.schema_version = schema_version
        self.components = components

    @classmethod
    def from_mapping(cls, mapping: Mapping[str, object]) -> 'McpCatalog':
        """Build a catalog from a strict mapping payload.

        Args:
            mapping (Mapping[str, object]): Input mapping.

        Returns:
            McpCatalog: Computed result.
        """
        _validate_top_level_keys(mapping)
        schema_version = _normalize_schema_version(_require_mapping_key(mapping, 'schema_version'))
        components = normalize_catalog_components(_require_mapping_key(mapping, 'components'))
        return cls(
            schema_version=schema_version,
            components=components,
        )


def resolve_catalog_config_path(
    path: Optional[Union[str, Path]] = None,
    *,
    root: Optional[Path] = None,
    env_key: str = DEFAULT_CATALOG_CONFIG_ENV,
    default_rel: Path = DEFAULT_CATALOG_CONFIG_REL,
) -> Path:
    """Resolve the MCP catalog config path.

    Args:
        path (Optional[Union[str, Path]]): Filesystem path.
        root (Optional[Path]): Input root.
        env_key (str): Input env key.
        default_rel (Path): Input default rel.

    Returns:
        Path: Computed result.

    Raises:
        ConfigError: Raised when the operation fails.
    """
    if path is not None:
        return resolve_config_path(path, base=root)
    env_raw = os.environ.get(env_key)
    if env_raw is not None:
        value = env_raw.strip()
        if not value:
            raise ConfigError('Empty MCP catalog config path override', key=env_key)
        return Path(value).expanduser().resolve()
    base = root or repo_root()
    candidate = (base / default_rel).resolve()
    if not candidate.exists():
        raise ConfigError(
            'Missing MCP catalog config',
            path=str(candidate),
        )
    return candidate


def load_catalog_mapping(
    path: Optional[Union[str, Path]] = None,
    *,
    root: Optional[Path] = None,
) -> Dict[str, object]:
    """Load the raw MCP catalog mapping from TOML config.

    Args:
        path (Optional[Union[str, Path]]): Filesystem path.
        root (Optional[Path]): Input root.

    Returns:
        Dict[str, object]: Computed result.
    """
    config_path = resolve_catalog_config_path(path, root=root)
    return load_config_mapping(config_path, section=None, base=root)


def load_mcp_catalog(
    path: Optional[Union[str, Path]] = None,
    *,
    root: Optional[Path] = None,
) -> McpCatalog:
    """Load and validate the MCP catalog configuration.

    Args:
        path (Optional[Union[str, Path]]): Filesystem path.
        root (Optional[Path]): Input root.

    Returns:
        McpCatalog: Computed result.
    """
    mapping = load_catalog_mapping(path, root=root)
    return McpCatalog.from_mapping(mapping)


def normalize_catalog_components(value: object) -> Dict[str, Dict[str, object]]:
    """Normalize raw catalog component metadata into a stable mapping.

    Args:
        value (object): Input value.

    Returns:
        Dict[str, Dict[str, object]]: Computed result.

    Raises:
        ConfigError: Raised when the operation fails.
    """
    payload = _require_mapping(value, key='components')
    components: Dict[str, Dict[str, object]] = {}
    for component_name, raw_component in payload.items():
        component = _require_non_empty_str(component_name, key='components').lower()
        if component in components:
            raise ConfigError('Duplicate component', key='components', component=component)
        component_mapping = _require_mapping(raw_component, key='components')
        for key in component_mapping:
            if key not in _COMPONENT_KEYS:
                raise ConfigError('Unknown component key', key=key, component=component)
        resource = _require_non_empty_str(
            _require_mapping_key(component_mapping, 'resource'),
            key='components.resource',
        )
        exports = _normalize_component_exports(
            _require_mapping_key(component_mapping, 'exports'),
            component=component,
        )
        required_env = _normalize_optional_name_list(
            component_mapping.get('required_env'),
            key='components.required_env',
        )
        components[component] = {
            'resource': resource,
            'exports': exports,
            'servers': tuple(cast(str, export['export_name']) for export in exports),
            'overrides': tuple(_derive_override_names(exports)),
            'required_env': required_env,
            'description': str(component_mapping.get('description', '') or ''),
        }
    if not components:
        raise ConfigError('At least one component is required', key='components')
    _validate_export_references(components)
    return components


# ============================================================================
# Private Helpers
# ============================================================================


def _validate_top_level_keys(mapping: Mapping[str, object]) -> None:
    for key in mapping:
        if key not in _TOP_LEVEL_KEYS:
            raise ConfigError('Unknown MCP catalog config key', key=key)
    for key in _TOP_LEVEL_KEYS:
        if key not in mapping:
            raise ConfigError('Missing MCP catalog config key', key=key)


def _normalize_schema_version(value: object) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ConfigError('MCP catalog schema_version must be an integer', key='schema_version')
    if value != CATALOG_SCHEMA_VERSION:
        raise ConfigError(
            'Unsupported MCP catalog schema_version',
            key='schema_version',
            expected=str(CATALOG_SCHEMA_VERSION),
            actual=str(value),
        )
    return value


def _require_mapping_key(mapping: Mapping[str, object], key: str) -> object:
    if key not in mapping:
        raise ConfigError('Missing MCP catalog config key', key=key)
    return mapping[key]


def _require_mapping(value: object, *, key: str) -> Mapping[str, object]:
    if not isinstance(value, Mapping):
        raise ConfigError('Expected mapping', key=key)
    return cast(Mapping[str, object], value)


def _require_non_empty_str(value: object, *, key: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ConfigError('Expected non-empty string', key=key)
    return value.strip()


def _normalize_component_exports(
    value: object,
    *,
    component: str,
) -> Tuple[Dict[str, object], ...]:
    payload = _require_mapping(value, key='components.exports')
    exports: List[Dict[str, object]] = []
    seen_ids: Set[str] = set()
    seen_export_names: Set[str] = set()
    for raw_export_id, raw_export in payload.items():
        export_id = _require_non_empty_str(raw_export_id, key='components.exports').lower()
        if export_id in seen_ids:
            raise ConfigError(
                'Duplicate component export id',
                key='components.exports',
                component=component,
                export_id=export_id,
            )
        export_mapping = _require_mapping(raw_export, key='components.exports')
        for key in export_mapping:
            if key not in _EXPORT_KEYS:
                raise ConfigError(
                    'Unknown component export key',
                    key=key,
                    component=component,
                    export_id=export_id,
                )
        source_server = _require_non_empty_str(
            _require_mapping_key(export_mapping, 'source_server'),
            key='components.exports.source_server',
        ).lower()
        export_name = _require_non_empty_str(
            _require_mapping_key(export_mapping, 'export_name'),
            key='components.exports.export_name',
        ).lower()
        if export_name in seen_export_names:
            raise ConfigError(
                'Duplicate export_name within component',
                key='components.exports.export_name',
                component=component,
                export_name=export_name,
            )
        replaces = _normalize_optional_lower_name_list(
            export_mapping.get('replaces'),
            key='components.exports.replaces',
        )
        if export_id in replaces:
            raise ConfigError(
                'Component export cannot replace itself',
                key='components.exports.replaces',
                component=component,
                export_id=export_id,
            )
        exports.append(
            {
                'id': export_id,
                'source_server': source_server,
                'export_name': export_name,
                'replaces': replaces,
            }
        )
        seen_ids.add(export_id)
        seen_export_names.add(export_name)
    if not exports:
        raise ConfigError(
            'Component must declare at least one export',
            key='components.exports',
            component=component,
        )
    return tuple(exports)


def _derive_override_names(exports: Tuple[Dict[str, object], ...]) -> List[str]:
    names: List[str] = []
    seen: Set[str] = set()
    for export in exports:
        replaces = cast(Tuple[str, ...], export['replaces'])
        if not replaces:
            continue
        export_name = cast(str, export['export_name'])
        if export_name in seen:
            continue
        seen.add(export_name)
        names.append(export_name)
    return names


def _validate_export_references(components: Mapping[str, Dict[str, object]]) -> None:
    export_index: Dict[str, Dict[str, str]] = {}
    for component_name, component in components.items():
        for export in cast(Tuple[Dict[str, object], ...], component['exports']):
            export_id = cast(str, export['id'])
            owner = export_index.get(export_id)
            if owner is not None:
                raise ConfigError(
                    'Duplicate export id across catalog components',
                    key='components.exports',
                    component=component_name,
                    export_id=export_id,
                    owner=owner['component'],
                )
            export_index[export_id] = {
                'component': component_name,
                'export_name': cast(str, export['export_name']),
            }
    for component_name, component in components.items():
        for export in cast(Tuple[Dict[str, object], ...], component['exports']):
            export_id = cast(str, export['id'])
            export_name = cast(str, export['export_name'])
            for replaced_id in cast(Tuple[str, ...], export['replaces']):
                target = export_index.get(replaced_id)
                if target is None:
                    raise ConfigError(
                        'Component export replaces unknown export id',
                        key='components.exports.replaces',
                        component=component_name,
                        export_id=export_id,
                        replaces=replaced_id,
                    )
                if target['export_name'] != export_name:
                    raise ConfigError(
                        'Component export replace target must share export_name',
                        key='components.exports.replaces',
                        component=component_name,
                        export_id=export_id,
                        replaces=replaced_id,
                        export_name=export_name,
                        target_export_name=target['export_name'],
                    )


def _normalize_name_list(value: object, *, key: str) -> Tuple[str, ...]:
    if not isinstance(value, list):
        raise ConfigError('Expected list of strings', key=key)
    names: List[str] = []
    seen: Set[str] = set()
    for raw_name in value:
        name = _require_non_empty_str(raw_name, key=key).lower()
        if name in seen:
            raise ConfigError('Duplicate name in list', key=key, value=name)
        seen.add(name)
        names.append(name)
    if not names:
        raise ConfigError('List must not be empty', key=key)
    return tuple(names)


def _normalize_optional_name_list(value: object, *, key: str) -> Tuple[str, ...]:
    if value is None:
        return ()
    if not isinstance(value, list):
        raise ConfigError('Expected list of strings', key=key)
    names: List[str] = []
    seen: Set[str] = set()
    for raw_name in value:
        name = _require_non_empty_str(raw_name, key=key)
        if name in seen:
            raise ConfigError('Duplicate name in list', key=key, value=name)
        seen.add(name)
        names.append(name)
    return tuple(names)


def _normalize_optional_lower_name_list(value: object, *, key: str) -> Tuple[str, ...]:
    if value is None:
        return ()
    if not isinstance(value, list):
        raise ConfigError('Expected list of strings', key=key)
    names: List[str] = []
    seen: Set[str] = set()
    for raw_name in value:
        name = _require_non_empty_str(raw_name, key=key).lower()
        if name in seen:
            raise ConfigError('Duplicate name in list', key=key, value=name)
        seen.add(name)
        names.append(name)
    return tuple(names)
