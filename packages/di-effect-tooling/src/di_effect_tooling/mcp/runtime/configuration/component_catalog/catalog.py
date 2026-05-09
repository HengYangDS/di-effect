"""MCP component catalog.

Responsibility: represent one normalized MCP component catalog.
Usage: import from assembly loading, materialization, and focused tests.
Boundary: catalog state only; loading and schema validation live in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Mapping

from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.mcp.runtime.configuration.component_catalog.schema.keys import (
    CATALOG_SCHEMA_VERSION,
)
from di_effect_tooling.mcp.runtime.configuration.component_catalog.schema.normalization import (
    normalize_catalog_components,
)
from di_effect_tooling.mcp.runtime.configuration.component_catalog.schema.normalization import (
    normalize_catalog_servers,
)
from di_effect_tooling.mcp.runtime.configuration.component_catalog.schema.validation import (
    normalize_catalog_schema_version,
)
from di_effect_tooling.mcp.runtime.configuration.component_catalog.schema.validation import (
    validate_catalog_top_level_keys,
)
from di_effect_tooling.mcp.runtime.configuration.schema.requirements import require_mapping_key

# ============================================================================
# Public API
# ============================================================================


@frozen
class McpCatalog:
    """Immutable MCP catalog loaded from tracked config."""

    schema_version: int
    servers: Dict[str, Dict[str, object]]
    components: Dict[str, Dict[str, object]]

    @classmethod
    def from_mapping(cls, mapping: Mapping[str, object]) -> 'McpCatalog':
        """Build a catalog from a strict mapping payload."""
        validate_catalog_top_level_keys(mapping)
        schema_version = normalize_catalog_schema_version(
            require_mapping_key(mapping, 'schema_version', context='MCP catalog config')
        )
        raw_servers = mapping.get('servers')
        if schema_version == CATALOG_SCHEMA_VERSION:
            servers = normalize_catalog_servers(
                require_mapping_key(mapping, 'servers', context='MCP catalog config')
            )
        else:
            servers = normalize_catalog_servers(raw_servers) if raw_servers is not None else {}
        components = normalize_catalog_components(
            require_mapping_key(mapping, 'components', context='MCP catalog config'),
            servers=servers or None,
        )
        return cls(
            schema_version=schema_version,
            servers=servers,
            components=components,
        )
