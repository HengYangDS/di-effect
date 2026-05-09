"""MCP component-catalog schema keys and constants."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_CATALOG_CONFIG_ENV = 'DI_EFFECT_MCP_CATALOG_CONFIG'
DEFAULT_CATALOG_CONFIG_REL = Path('.config') / 'tooling' / 'mcp' / 'catalog.toml'
CATALOG_SCHEMA_VERSION = 2
SUPPORTED_CATALOG_SCHEMA_VERSIONS = (CATALOG_SCHEMA_VERSION,)
CATALOG_TOP_LEVEL_KEYS = (
    'components',
    'schema_version',
    'servers',
)
REQUIRED_CATALOG_TOP_LEVEL_KEYS = (
    'components',
    'schema_version',
)
CATALOG_COMPONENT_KEYS = (
    'comment',
    'description',
    'exports',
    'required_env',
    'resource',
)
CATALOG_EXPORT_KEYS = (
    'export_name',
    'replaces',
    'server',
    'source_server',
)
CATALOG_SERVER_RESERVED_KEYS = ('source_server',)
