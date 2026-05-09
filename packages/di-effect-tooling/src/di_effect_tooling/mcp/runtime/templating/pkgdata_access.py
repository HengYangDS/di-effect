"""MCP pkgdata access helpers.

Responsibility: Read packaged MCP static data files from pkgdata.
Usage: Import and call read_mcp_pkgdata_text for MCP templates/runtime defaults.
Boundary: Package-resource reads only.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional

from di_effect_tooling.package_resources import read_package_resource_text

# ============================================================================
# Types and Constants
# ============================================================================

_PACKAGE_NAME = 'di_effect_tooling'
_MCP_PKGDATA_PATH = ('pkgdata', 'mcp')

# ============================================================================
# Public API
# ============================================================================


def read_mcp_pkgdata_text(name: str, *, required: bool, missing_prefix: str) -> Optional[str]:
    """Read MCP pkgdata text file."""
    return read_package_resource_text(
        _PACKAGE_NAME,
        (*_MCP_PKGDATA_PATH, name),
        required=required,
        missing_prefix=missing_prefix,
        missing_target=name,
    )
