"""MCP template loading helpers.

Responsibility: Load packaged MCP JSON templates.
Usage: Call load_template_text/load_shared_template_text for template content.
Boundary: Reads package resources only.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional

from di_effect_compat.resources import files
from di_effect_core.constants import DEFAULT_ENCODING

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'load_shared_template_text',
    'load_template_text',
]

# ============================================================================
# Types and Constants
# ============================================================================

_TEMPLATE_FILE = 'mcp.json'
_SHARED_TEMPLATE_FILE = 'mcp.shared.json'
_PKGDATA_MCP_PATH = ('pkgdata', 'mcp')

# ============================================================================
# Public API
# ============================================================================


def load_template_text() -> str:
    """Return the default MCP template text.

    Returns:
        str: Default MCP template text.
    """
    return _load_resource_text(_TEMPLATE_FILE, required=True) or ''


def load_shared_template_text() -> Optional[str]:
    """Return the shared MCP template overlay text when available.

    Returns:
        Optional[str]: Shared MCP template overlay text.
    """
    return _load_resource_text(_SHARED_TEMPLATE_FILE, required=False)


# ============================================================================
# Private Helpers
# ============================================================================


def _load_resource_text(name: str, *, required: bool) -> Optional[str]:
    """Load a template resource as text.

    Args:
        name (str): Resource filename.
        required (bool): Whether the resource is required.

    Returns:
        Optional[str]: Resource text when available.

    Raises:
        FileNotFoundError: If a required resource is missing.
    """
    resource = files('di_effect_tooling').joinpath(*_PKGDATA_MCP_PATH, name)
    try:
        return str(resource.read_text(encoding=DEFAULT_ENCODING))
    except FileNotFoundError as exc:
        if required:
            message = f'Missing MCP template resource: {name}'
            raise FileNotFoundError(message) from exc
        return None
