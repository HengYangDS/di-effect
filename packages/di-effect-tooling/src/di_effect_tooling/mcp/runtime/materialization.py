"""MCP catalog materialization helpers.

Responsibility: Materialize tracked concrete server/catalog definitions into pkgdata payloads.
Usage: Import helpers when generating packaged MCP component overlay JSON.
Boundary: Pure payload construction only; no file IO.
"""

# ============================================================================
# Imports
# ============================================================================

from copy import deepcopy
from typing import Dict
from typing import Mapping
from typing import Tuple
from typing import cast

from di_effect_core.exceptions.config import ConfigError
from di_effect_tooling.mcp.runtime.catalog import McpCatalog

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'materialize_catalog_component_payload',
    'materialize_catalog_resource_payloads',
]

# ============================================================================
# Public API
# ============================================================================


def materialize_catalog_component_payload(
    component_name: str,
    component: Mapping[str, object],
    *,
    servers: Mapping[str, Dict[str, object]],
) -> Dict[str, object]:
    """Materialize one catalog component into pkgdata MCP JSON payload.

    Args:
        component_name (str): Component name for diagnostics.
        component (Mapping[str, object]): Normalized component entry.
        servers (Mapping[str, Dict[str, object]]): Normalized concrete servers.

    Returns:
        Dict[str, object]: JSON-serializable MCP payload.

    Raises:
        ConfigError: Raised when the component payload is internally inconsistent.
    """
    payload: Dict[str, object] = {}
    comment = str(component.get('comment', '') or '')
    if comment:
        payload['_comment'] = comment
    mcp_servers: Dict[str, object] = {}
    for export in cast(Tuple[Dict[str, object], ...], component['exports']):
        server_id = cast(str, export.get('server_id', ''))
        if not server_id:
            raise ConfigError(
                'Catalog component export is missing concrete server identity',
                key='components.exports.server',
                component=component_name,
                export_id=cast(str, export['id']),
            )
        source_server = cast(str, export['source_server'])
        if source_server in mcp_servers:
            raise ConfigError(
                'Catalog component materialization would duplicate source server',
                key='components.exports.source_server',
                component=component_name,
                source_server=source_server,
            )
        server = servers.get(server_id)
        if server is None:
            raise ConfigError(
                'Catalog component export references unknown concrete server',
                key='components.exports.server',
                component=component_name,
                export_id=cast(str, export['id']),
                server=server_id,
            )
        mcp_servers[source_server] = deepcopy(cast(Dict[str, object], server['payload']))
    payload['mcpServers'] = mcp_servers
    return payload


def materialize_catalog_resource_payloads(catalog: McpCatalog) -> Dict[str, Dict[str, object]]:
    """Materialize all catalog components into pkgdata resource payloads.

    Args:
        catalog (McpCatalog): Normalized catalog.

    Returns:
        Dict[str, Dict[str, object]]: Mapping of resource name to payload.

    Raises:
        ConfigError: Raised when component resource names collide during materialization.
    """
    payloads: Dict[str, Dict[str, object]] = {}
    for component_name, component in catalog.components.items():
        resource = cast(str, component['resource'])
        if resource in payloads:
            raise ConfigError(
                'Duplicate component resource during materialization',
                key='components.resource',
                component=component_name,
                resource=resource,
            )
        payloads[resource] = materialize_catalog_component_payload(
            component_name,
            component,
            servers=catalog.servers,
        )
    return payloads
