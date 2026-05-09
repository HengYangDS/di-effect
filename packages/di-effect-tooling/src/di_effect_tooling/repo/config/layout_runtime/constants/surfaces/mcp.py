"""MCP template layout constants.

Responsibility: own MCP pkgdata template paths used by config layout checks.
Usage: import from tools env contract checks.
Boundary: MCP template constants only.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

# ============================================================================
# Types and Constants
# ============================================================================

MCP_TEMPLATE_DIR = Path('packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp')
MCP_TEMPLATE_GLOB = 'mcp*.json'
