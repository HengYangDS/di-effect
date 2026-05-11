"""MCP configuration path constants.

Responsibility: Own MCP configuration file and environment-key defaults.
Usage: Import from MCP runtime loaders and repo governance checks that read MCP config.
Boundary: Constants only; no file IO, parsing, or MCP assembly semantics.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_ASSEMBLY_CONFIG_ENV = 'DI_EFFECT_MCP_ASSEMBLY_CONFIG'
DEFAULT_ASSEMBLY_CONFIG_REL = Path('.config') / 'tooling' / 'mcp' / 'assembly.toml'
