"""MCP pkgdata access helpers.

Responsibility: Read packaged MCP static data files from pkgdata.
Usage: Import and call read_mcp_pkgdata_text for MCP templates/runtime defaults.
Boundary: Package-resource reads only.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional

from di_effect_compat.resources import files
from di_effect_core.constants import DEFAULT_ENCODING
from di_effect_stdlib.io.text import read_text

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'read_mcp_pkgdata_text',
]

# ============================================================================
# Types and Constants
# ============================================================================

_PACKAGE_NAME = 'di_effect_tooling'
_MCP_PKGDATA_PATH = ('pkgdata', 'mcp')

# ============================================================================
# Public API
# ============================================================================


def read_mcp_pkgdata_text(name: str, *, required: bool, missing_prefix: str) -> Optional[str]:
    """Read MCP pkgdata text file.

    Args:
        name (str): Resource filename under ``pkgdata/mcp``.
        required (bool): Whether missing resource should raise.
        missing_prefix (str): Error prefix for required missing resource.

    Returns:
        Optional[str]: Resource text when available.

    Raises:
        FileNotFoundError: If required resource is missing.
    """
    resource = files(_PACKAGE_NAME).joinpath(*_MCP_PKGDATA_PATH, name)
    try:
        return read_text(resource, encoding=DEFAULT_ENCODING)
    except FileNotFoundError as exc:
        if not required:
            return None
        message = '{0}: {1}'.format(missing_prefix, name)
        raise FileNotFoundError(message) from exc
