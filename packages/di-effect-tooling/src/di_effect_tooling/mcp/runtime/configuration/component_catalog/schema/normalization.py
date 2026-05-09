"""MCP component-catalog schema normalization."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List
from typing import Mapping
from typing import Optional
from typing import Set
from typing import Tuple
from typing import cast

from di_effect_core.exceptions.configuration.config import ConfigError
from di_effect_tooling.mcp.runtime.configuration.component_catalog.schema.keys import (
    CATALOG_COMPONENT_KEYS,
)
from di_effect_tooling.mcp.runtime.configuration.component_catalog.schema.keys import (
    CATALOG_EXPORT_KEYS,
)
from di_effect_tooling.mcp.runtime.configuration.component_catalog.schema.keys import (
    CATALOG_SERVER_RESERVED_KEYS,
)
from di_effect_tooling.mcp.runtime.configuration.schema.normalization import normalize_json_value
from di_effect_tooling.mcp.runtime.configuration.schema.normalization import (
    normalize_optional_lower_name_list,
)
from di_effect_tooling.mcp.runtime.configuration.schema.normalization import (
    normalize_optional_name_list,
)
from di_effect_tooling.mcp.runtime.configuration.schema.requirements import require_mapping
from di_effect_tooling.mcp.runtime.configuration.schema.requirements import require_mapping_key
from di_effect_tooling.mcp.runtime.configuration.schema.requirements import require_non_empty_str

# ============================================================================
# Public API
# ============================================================================


def normalize_catalog_servers(value: object) -> Dict[str, Dict[str, object]]:
    """Normalize raw concrete server metadata into a stable mapping."""
    payload = require_mapping(value, key='servers')
    servers: Dict[str, Dict[str, object]] = {}
    for raw_server_id, raw_server in payload.items():
        server_id = require_non_empty_str(raw_server_id, key='servers').lower()
        if server_id in servers:
            raise ConfigError('Duplicate concrete server id', key='servers', server=server_id)
        server_mapping = require_mapping(raw_server, key='servers')
        source_server = require_non_empty_str(
            server_mapping.get('source_server', server_id),
            key='servers.source_server',
        ).lower()
        payload_mapping: Dict[str, object] = {}
        for key, raw_value in server_mapping.items():
            if key in CATALOG_SERVER_RESERVED_KEYS:
                continue
            payload_mapping[key] = normalize_json_value(
                raw_value,
                key=f'servers.{server_id}.{key}',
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
    """Normalize raw catalog component metadata into a stable mapping."""
    payload = require_mapping(value, key='components')
    components: Dict[str, Dict[str, object]] = {}
    for component_name, raw_component in payload.items():
        component = require_non_empty_str(component_name, key='components').lower()
        if component in components:
            raise ConfigError('Duplicate component', key='components', component=component)
        component_mapping = require_mapping(raw_component, key='components')
        for key in component_mapping:
            if key not in CATALOG_COMPONENT_KEYS:
                raise ConfigError('Unknown component key', key=key, component=component)
        resource = require_non_empty_str(
            require_mapping_key(component_mapping, 'resource', context='MCP catalog config'),
            key='components.resource',
        )
        exports = _normalize_component_exports(
            require_mapping_key(component_mapping, 'exports', context='MCP catalog config'),
            component=component,
            servers=servers,
        )
        required_env = normalize_optional_name_list(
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


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_component_exports(  # noqa: C901
    value: object,
    *,
    component: str,
    servers: Optional[Mapping[str, Dict[str, object]]],
) -> Tuple[Dict[str, object], ...]:
    payload = require_mapping(value, key='components.exports')
    exports: List[Dict[str, object]] = []
    seen_ids: Set[str] = set()
    seen_export_names: Set[str] = set()
    seen_source_servers: Set[str] = set()
    for raw_export_id, raw_export in payload.items():
        export_id = require_non_empty_str(raw_export_id, key='components.exports').lower()
        if export_id in seen_ids:
            raise ConfigError(
                'Duplicate component export id',
                key='components.exports',
                component=component,
                export_id=export_id,
            )
        export_mapping = require_mapping(raw_export, key='components.exports')
        for key in export_mapping:
            if key not in CATALOG_EXPORT_KEYS:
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
            server_id = require_non_empty_str(
                require_mapping_key(export_mapping, 'server', context='MCP catalog config'),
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
            source_server = require_non_empty_str(
                require_mapping_key(
                    export_mapping,
                    'source_server',
                    context='MCP catalog config',
                ),
                key='components.exports.source_server',
            ).lower()
        export_name_raw = export_mapping.get('export_name', source_server)
        export_name = require_non_empty_str(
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
        replaces = normalize_optional_lower_name_list(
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
            'Concrete server args must be a list',
            key='servers.args',
            server=server_id,
        )
    env = payload.get('env')
    if env is not None and not isinstance(env, dict):
        raise ConfigError(
            'Concrete server env must be a mapping',
            key='servers.env',
            server=server_id,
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
