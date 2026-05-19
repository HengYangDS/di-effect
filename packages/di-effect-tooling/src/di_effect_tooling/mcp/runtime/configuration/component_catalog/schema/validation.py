"""MCP component-catalog schema validation."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping

from di_effect_tooling.mcp.runtime.configuration.component_catalog.schema.keys import (
    CATALOG_TOP_LEVEL_KEYS,
)
from di_effect_tooling.mcp.runtime.configuration.component_catalog.schema.keys import (
    REQUIRED_CATALOG_TOP_LEVEL_KEYS,
)
from di_effect_tooling.mcp.runtime.configuration.component_catalog.schema.keys import (
    SUPPORTED_CATALOG_SCHEMA_VERSIONS,
)
from di_effect_tooling.mcp.runtime.configuration.schema.validation import normalize_schema_version
from di_effect_tooling.mcp.runtime.configuration.schema.validation import validate_mapping_keys

# ============================================================================
# Public API
# ============================================================================


def validate_catalog_top_level_keys(mapping: Mapping[str, object]) -> None:
    """Validate required and allowed top-level MCP catalog keys."""
    validate_mapping_keys(
        mapping,
        CATALOG_TOP_LEVEL_KEYS,
        context='MCP catalog config',
        required_keys=REQUIRED_CATALOG_TOP_LEVEL_KEYS,
    )


def normalize_catalog_schema_version(value: object) -> int:
    """Validate one MCP catalog schema version token."""
    return normalize_schema_version(
        value,
        supported=SUPPORTED_CATALOG_SCHEMA_VERSIONS,
        context='MCP catalog',
    )
