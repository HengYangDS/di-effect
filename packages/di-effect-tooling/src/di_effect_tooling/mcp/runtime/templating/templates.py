"""MCP template loading helpers.

Responsibility: Load the packaged default MCP JSON template.
Usage: Call ``load_template_text`` when rendering managed MCP configs.
Boundary: Reads package resources only.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.mcp.runtime.templating.pkgdata_access import read_mcp_pkgdata_text

# ============================================================================
# Types and Constants
# ============================================================================

_TEMPLATE_FILE = 'mcp.json'

# ============================================================================
# Public API
# ============================================================================


def load_template_text() -> str:
    """Return the default MCP template text."""
    return (
        read_mcp_pkgdata_text(
            _TEMPLATE_FILE,
            required=True,
            missing_prefix='Missing MCP template resource',
        )
        or ''
    )
