"""MCP component-catalog assembly projection."""

# ============================================================================
# Imports
# ============================================================================

from typing import TYPE_CHECKING
from typing import Dict
from typing import Tuple
from typing import cast

# ============================================================================
# Type Checking
# ============================================================================

if TYPE_CHECKING:
    from di_effect_tooling.mcp.runtime.configuration.component_catalog.catalog import McpCatalog

# ============================================================================
# Public API
# ============================================================================


def build_assembly_component_mapping(catalog: 'McpCatalog') -> Dict[str, object]:
    """Render normalized catalog components into the assembly input shape."""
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
