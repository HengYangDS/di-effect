"""MCP component catalog helpers.

Responsibility: Load and validate tracked MCP server/component ownership metadata.
Usage: Call ``load_mcp_catalog`` when concrete MCP server definitions are needed.
Boundary: Config parsing and normalization only; no template rendering.
"""

# ============================================================================
# Imports
# ============================================================================

import json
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
from di_effect_tooling.mcp.runtime.pkgdata_access import read_mcp_pkgdata_text
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'CATALOG_SCHEMA_VERSION',
    'DEFAULT_CATALOG_CONFIG_ENV',
    'DEFAULT_CATALOG_CONFIG_REL',
    'McpCatalog',
    'build_assembly_component_mapping',
    'load_catalog_mapping',
    'load_mcp_catalog',
    'normalize_catalog_components',
    'normalize_catalog_servers',
    'resolve_catalog_config_path',
]

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_CATALOG_CONFIG_ENV = 'DI_EFFECT_MCP_CATALOG_CONFIG'
DEFAULT_CATALOG_CONFIG_REL = Path('.config') / 'tooling' / 'mcp' / 'catalog.toml'
CATALOG_SCHEMA_VERSION = 2
_LEGACY_CATALOG_SCHEMA_VERSION = 1
_SUPPORTED_SCHEMA_VERSIONS = (
    _LEGACY_CATALOG_SCHEMA_VERSION,
    CATALOG_SCHEMA_VERSION,
)

_TOP_LEVEL_KEYS = (
    'components',
    'schema_version',
    'servers',
)
_REQUIRED_TOP_LEVEL_KEYS = (
    'components',
    'schema_version',
)
_COMPONENT_KEYS = (
    'comment',
    'description',
    'exports',
    'required_env',
    'resource',
)
_EXPORT_KEYS = (
    'export_name',
    'replaces',
    'server',
    'source_server',
)
_SERVER_RESERVED_KEYS = ('source_server',)

# ============================================================================
# Public API
# ============================================================================


class McpCatalog(object):
    """Immutable MCP catalog loaded from tracked config."""

    __slots__ = (
        'components',
        'schema_version',
        'servers',
    )

    def __init__(
        self,
        *,
        schema_version: int,
        servers: Dict[str, Dict[str, object]],
        components: Dict[str, Dict[str, object]],
    ) -> None:
        """Initialize the catalog with normalized structures.

        Args:
            schema_version (int): Input schema version.
            servers (Dict[str, Dict[str, object]]): Concrete server definitions.
            components (Dict[str, Dict[str, object]]): Component definitions.
        """
        self.schema_version = schema_version
        self.servers = servers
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
        raw_servers = mapping.get('servers')
        if schema_version == CATALOG_SCHEMA_VERSION:
            servers = normalize_catalog_servers(_require_mapping_key(mapping, 'servers'))
        else:
            servers = normalize_catalog_servers(raw_servers) if raw_servers is not None else {}
        components = normalize_catalog_components(
            _require_mapping_key(mapping, 'components'),
            servers=servers or None,
        )
        return cls(
            schema_version=schema_version,
            servers=servers,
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
    catalog = McpCatalog.from_mapping(mapping)
    if catalog.servers or catalog.schema_version != _LEGACY_CATALOG_SCHEMA_VERSION:
        return catalog
    return _backfill_legacy_catalog_servers(catalog)


def normalize_catalog_servers(value: object) -> Dict[str, Dict[str, object]]:
    """Normalize raw concrete server metadata into a stable mapping.

    Args:
        value (object): Input value.

    Returns:
        Dict[str, Dict[str, object]]: Computed result.

    Raises:
        ConfigError: Raised when the server payload is malformed.
    """
    payload = _require_mapping(value, key='servers')
    servers: Dict[str, Dict[str, object]] = {}
    for raw_server_id, raw_server in payload.items():
        server_id = _require_non_empty_str(raw_server_id, key='servers').lower()
        if server_id in servers:
            raise ConfigError('Duplicate concrete server id', key='servers', server=server_id)
        server_mapping = _require_mapping(raw_server, key='servers')
        source_server = _require_non_empty_str(
            server_mapping.get('source_server', server_id),
            key='servers.source_server',
        ).lower()
        payload_mapping: Dict[str, object] = {}
        for key, raw_value in server_mapping.items():
            if key in _SERVER_RESERVED_KEYS:
                continue
            payload_mapping[key] = _normalize_json_value(
                raw_value,
                key='servers.{0}.{1}'.format(server_id, key),
            )
        if not payload_mapping:
            raise ConfigError('Concrete server payload must not be empty', key='servers')
        _validate_server_payload(server_id, source_server=source_server, payload=payload_mapping)
        servers[server_id] = {
            'id': server_id,
            'source_server': source_server,
            'payload': payload_mapping,
        }
    if not servers:
        raise ConfigError('At least one concrete server is required', key='servers')
    return servers


def normalize_catalog_components(
    value: object,
    *,
    servers: Optional[Mapping[str, Dict[str, object]]] = None,
) -> Dict[str, Dict[str, object]]:
    """Normalize raw catalog component metadata into a stable mapping.

    Args:
        value (object): Input value.
        servers (Optional[Mapping[str, Dict[str, object]]]): Concrete server mapping.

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
            servers=servers,
        )
        required_env = _normalize_optional_name_list(
            component_mapping.get('required_env'),
            key='components.required_env',
        )
        components[component] = {
            'resource': resource,
            'exports': exports,
            'servers': tuple(cast(str, export['export_name']) for export in exports),
            'source_servers': tuple(cast(str, export['source_server']) for export in exports),
            'overrides': tuple(_derive_override_names(exports)),
            'required_env': required_env,
            'description': str(component_mapping.get('description', '') or ''),
            'comment': str(component_mapping.get('comment', '') or ''),
        }
    if not components:
        raise ConfigError('At least one component is required', key='components')
    _validate_component_references(components, servers=servers)
    return components


def build_assembly_component_mapping(catalog: McpCatalog) -> Dict[str, object]:
    """Render normalized catalog components into the assembly input shape.

    Args:
        catalog (McpCatalog): Normalized catalog.

    Returns:
        Dict[str, object]: Assembly-compatible component mapping.
    """
    mapping: Dict[str, object] = {}
    for component_name, component in catalog.components.items():
        entry: Dict[str, object] = {
            'resource': cast(str, component['resource']),
            'exports': {},
        }
        description = cast(str, component['description'])
        if description:
            entry['description'] = description
        required_env = cast(Tuple[str, ...], component['required_env'])
        if required_env:
            entry['required_env'] = list(required_env)
        exports_mapping = cast(Dict[str, object], entry['exports'])
        for export in cast(Tuple[Dict[str, object], ...], component['exports']):
            export_entry: Dict[str, object] = {
                'source_server': cast(str, export['source_server']),
                'export_name': cast(str, export['export_name']),
            }
            replaces = cast(Tuple[str, ...], export['replaces'])
            if replaces:
                export_entry['replaces'] = list(replaces)
            exports_mapping[cast(str, export['id'])] = export_entry
        mapping[component_name] = entry
    return mapping


# ============================================================================
# Private Helpers
# ============================================================================


def _validate_top_level_keys(mapping: Mapping[str, object]) -> None:
    for key in mapping:
        if key not in _TOP_LEVEL_KEYS:
            raise ConfigError('Unknown MCP catalog config key', key=key)
    for key in _REQUIRED_TOP_LEVEL_KEYS:
        if key not in mapping:
            raise ConfigError('Missing MCP catalog config key', key=key)


def _normalize_schema_version(value: object) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ConfigError('MCP catalog schema_version must be an integer', key='schema_version')
    if value not in _SUPPORTED_SCHEMA_VERSIONS:
        raise ConfigError(
            'Unsupported MCP catalog schema_version',
            key='schema_version',
            expected=','.join(str(item) for item in _SUPPORTED_SCHEMA_VERSIONS),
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


def _normalize_component_exports(  # noqa: C901
    value: object,
    *,
    component: str,
    servers: Optional[Mapping[str, Dict[str, object]]],
) -> Tuple[Dict[str, object], ...]:
    payload = _require_mapping(value, key='components.exports')
    exports: List[Dict[str, object]] = []
    seen_ids: Set[str] = set()
    seen_export_names: Set[str] = set()
    seen_source_servers: Set[str] = set()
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
        source_server = ''
        server_id = ''
        if 'server' in export_mapping and 'source_server' in export_mapping:
            raise ConfigError(
                'Component export must not define both server and source_server',
                key='components.exports',
                component=component,
                export_id=export_id,
            )
        if 'server' in export_mapping:
            if servers is None:
                raise ConfigError(
                    'Component export server reference requires catalog servers',
                    key='components.exports.server',
                    component=component,
                    export_id=export_id,
                )
            server_id = _require_non_empty_str(
                _require_mapping_key(export_mapping, 'server'),
                key='components.exports.server',
            ).lower()
            server = servers.get(server_id)
            if server is None:
                raise ConfigError(
                    'Component export references unknown concrete server',
                    key='components.exports.server',
                    component=component,
                    export_id=export_id,
                    server=server_id,
                )
            source_server = cast(str, server['source_server'])
        else:
            source_server = _require_non_empty_str(
                _require_mapping_key(export_mapping, 'source_server'),
                key='components.exports.source_server',
            ).lower()
        export_name_raw = export_mapping.get('export_name', source_server)
        export_name = _require_non_empty_str(
            export_name_raw,
            key='components.exports.export_name',
        ).lower()
        if export_name in seen_export_names:
            raise ConfigError(
                'Duplicate export_name within component',
                key='components.exports.export_name',
                component=component,
                export_name=export_name,
            )
        if source_server in seen_source_servers:
            raise ConfigError(
                'Duplicate source_server within component',
                key='components.exports.source_server',
                component=component,
                source_server=source_server,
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
                'server_id': server_id,
                'source_server': source_server,
                'export_name': export_name,
                'replaces': replaces,
            }
        )
        seen_ids.add(export_id)
        seen_export_names.add(export_name)
        seen_source_servers.add(source_server)
    if not exports:
        raise ConfigError(
            'Component must declare at least one export',
            key='components.exports',
            component=component,
        )
    return tuple(exports)


def _validate_server_payload(
    server_id: str,
    *,
    source_server: str,
    payload: Mapping[str, object],
) -> None:
    command = payload.get('command')
    url = payload.get('url')
    has_command = isinstance(command, str) and bool(command.strip())
    has_url = isinstance(url, str) and bool(url.strip())
    if not has_command and not has_url:
        raise ConfigError(
            'Concrete server payload must define a non-empty command or url',
            key='servers',
            server=server_id,
            source_server=source_server,
        )
    args = payload.get('args')
    if args is not None and not isinstance(args, list):
        raise ConfigError(
            'Concrete server args must be a list', key='servers.args', server=server_id
        )
    env = payload.get('env')
    if env is not None and not isinstance(env, dict):
        raise ConfigError(
            'Concrete server env must be a mapping', key='servers.env', server=server_id
        )
    meta = payload.get('_meta')
    if meta is not None and not isinstance(meta, dict):
        raise ConfigError(
            'Concrete server _meta must be a mapping',
            key='servers._meta',
            server=server_id,
        )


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


def _validate_component_references(  # noqa: C901
    components: Mapping[str, Dict[str, object]],
    *,
    servers: Optional[Mapping[str, Dict[str, object]]],
) -> None:
    export_index: Dict[str, Dict[str, str]] = {}
    resource_index: Dict[str, str] = {}
    for component_name, component in components.items():
        resource = cast(str, component['resource'])
        resource_owner = resource_index.get(resource)
        if resource_owner is not None:
            raise ConfigError(
                'Duplicate component resource',
                key='components.resource',
                component=component_name,
                resource=resource,
                owner=resource_owner,
            )
        resource_index[resource] = component_name
        for export in cast(Tuple[Dict[str, object], ...], component['exports']):
            export_id = cast(str, export['id'])
            export_owner = export_index.get(export_id)
            if export_owner is not None:
                raise ConfigError(
                    'Duplicate export id across catalog components',
                    key='components.exports',
                    component=component_name,
                    export_id=export_id,
                    owner=export_owner['component'],
                )
            server_id = cast(str, export.get('server_id', ''))
            if server_id and servers is not None and server_id not in servers:
                raise ConfigError(
                    'Component export references unknown concrete server',
                    key='components.exports.server',
                    component=component_name,
                    export_id=export_id,
                    server=server_id,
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


def _normalize_json_value(value: object, *, key: str) -> object:
    if value is None:
        return None
    if isinstance(value, bool):
        return value
    if isinstance(value, (str, int, float)):
        return value
    if isinstance(value, list):
        return [_normalize_json_value(item, key=key) for item in value]
    if isinstance(value, Mapping):
        normalized: Dict[str, object] = {}
        for raw_key, raw_item in value.items():
            item_key = _require_non_empty_str(raw_key, key=key)
            normalized[item_key] = _normalize_json_value(
                raw_item,
                key='{0}.{1}'.format(key, item_key),
            )
        return normalized
    raise ConfigError('Expected JSON-serializable value', key=key)


def _backfill_legacy_catalog_servers(catalog: McpCatalog) -> McpCatalog:
    """Backfill concrete server payloads for legacy schema-1 catalog configs.

    The historical catalog only owned component/export routing while the concrete payloads lived in
    tracked pkgdata JSON resources. New runtime helpers need concrete server payloads, so legacy
    configs are upgraded in-memory by reading the existing pkgdata resources instead of forcing an
    all-at-once catalog migration.

    Args:
        catalog (McpCatalog): Parsed legacy MCP catalog.

    Returns:
        McpCatalog: Catalog with concrete server payloads materialized per export.

    Raises:
        ConfigError: If a referenced source server or pkgdata payload is invalid.
    """
    servers: Dict[str, Dict[str, object]] = {}
    components: Dict[str, Dict[str, object]] = {}
    for component_name, component in catalog.components.items():
        resource = cast(str, component['resource'])
        payload = _load_catalog_resource_payload(resource)
        server_payloads = _require_resource_servers(
            payload,
            component=component_name,
            resource=resource,
        )
        updated_exports: List[Dict[str, object]] = []
        for export in cast(Tuple[Dict[str, object], ...], component['exports']):
            export_id = cast(str, export['id'])
            source_server = cast(str, export['source_server'])
            if source_server not in server_payloads:
                raise ConfigError(
                    'Legacy MCP catalog resource is missing source server payload',
                    key='components.exports.source_server',
                    component=component_name,
                    resource=resource,
                    source_server=source_server,
                )
            servers[export_id] = {
                'id': export_id,
                'source_server': source_server,
                'payload': _normalize_json_value(
                    server_payloads[source_server],
                    key='components.exports.server',
                ),
            }
            updated_export = dict(export)
            updated_export['server_id'] = export_id
            updated_exports.append(updated_export)
        updated_component = dict(component)
        comment = str(updated_component.get('comment', '') or '').strip()
        if not comment:
            raw_comment = payload.get('_comment')
            if isinstance(raw_comment, str) and raw_comment.strip():
                updated_component['comment'] = raw_comment.strip()
        updated_component['exports'] = tuple(updated_exports)
        components[component_name] = updated_component
    return McpCatalog(
        schema_version=catalog.schema_version,
        servers=servers,
        components=components,
    )


def _load_catalog_resource_payload(resource: str) -> Mapping[str, object]:
    """Load one pkgdata MCP JSON resource as a validated mapping.

    Args:
        resource (str): Package-data MCP resource path.

    Returns:
        Mapping[str, object]: Parsed JSON object payload.

    Raises:
        ConfigError: If the resource payload is not valid JSON or not a JSON object.
    """
    text = (
        read_mcp_pkgdata_text(
            resource,
            required=True,
            missing_prefix='Missing MCP catalog pkgdata resource',
        )
        or ''
    )
    try:
        payload = json.loads(text)
    except ValueError as exc:
        raise ConfigError(
            'Invalid MCP catalog pkgdata resource JSON',
            key='components.resource',
            resource=resource,
        ) from exc
    if not isinstance(payload, Mapping):
        raise ConfigError(
            'MCP catalog pkgdata resource must be a JSON object',
            key='components.resource',
            resource=resource,
        )
    return cast(Mapping[str, object], payload)


def _require_resource_servers(
    payload: Mapping[str, object],
    *,
    component: str,
    resource: str,
) -> Mapping[str, object]:
    """Return the ``mcpServers`` mapping from one pkgdata resource payload.

    Args:
        payload (Mapping[str, object]): Parsed pkgdata resource payload.
        component (str): Catalog component name for error context.
        resource (str): Package-data resource path for error context.

    Returns:
        Mapping[str, object]: Raw ``mcpServers`` mapping from the resource payload.

    Raises:
        ConfigError: If the payload does not define an object-valued ``mcpServers`` field.
    """
    raw_servers = payload.get('mcpServers')
    if not isinstance(raw_servers, Mapping):
        raise ConfigError(
            'MCP catalog pkgdata resource must define object field "mcpServers"',
            key='components.resource',
            component=component,
            resource=resource,
        )
    return cast(Mapping[str, object], raw_servers)
