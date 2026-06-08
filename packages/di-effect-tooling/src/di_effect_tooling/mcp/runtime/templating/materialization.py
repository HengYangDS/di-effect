"""MCP catalog materialization helpers.

Responsibility: Materialize tracked concrete server/catalog definitions into pkgdata payloads.
Usage: Import helpers when generating packaged MCP component overlay JSON.
Boundary: Pure payload construction only; no file IO.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from copy import deepcopy
from typing import cast

from di_effect_core.exceptions.configuration.config import ConfigError
from di_effect_tooling.mcp.runtime.configuration.component_catalog.catalog import McpCatalog

# ============================================================================
# Public API
# ============================================================================


def materialize_catalog_component_payload(
    component_name: str,
    component: Mapping[str, object],
    *,
    servers: Mapping[str, dict[str, object]],
) -> dict[str, object]:
    """Materialize one catalog component into pkgdata MCP JSON payload."""
    payload: dict[str, object] = {}
    comment = str(component.get('comment', '') or '')
    if comment:
        payload['_comment'] = comment
    mcp_servers: dict[str, object] = {}
    for export in cast('tuple[dict[str, object], ...]', component['exports']):
        server_id = cast('str', export.get('server_id', ''))
        if not server_id:
            raise ConfigError(
                'Catalog component export is missing concrete server identity',
                key='components.exports.server',
                component=component_name,
                export_id=cast('str', export['id']),
            )
        source_server = cast('str', export['source_server'])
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
                export_id=cast('str', export['id']),
                server=server_id,
            )
        mcp_servers[source_server] = deepcopy(cast('dict[str, object]', server['payload']))
    payload['mcpServers'] = mcp_servers
    return payload


def materialize_catalog_resource_payloads(catalog: McpCatalog) -> dict[str, dict[str, object]]:
    """Materialize all catalog components into pkgdata resource payloads."""
    payloads: dict[str, dict[str, object]] = {}
    for component_name, component in catalog.components.items():
        resource = cast('str', component['resource'])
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
