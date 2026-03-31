"""Shared MCP client config path helpers.

Responsibility: Provide environment-backed default MCP client config paths.
Usage: Import from config, CLI, or MCP runtime helpers when resolving client config files.
Boundary: Pure path resolution; no filesystem mutation.
"""

# ============================================================================
# Imports
# ============================================================================

import os

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'AI_MCP_CONFIG_ENV',
    'JUNIE_MCP_CONFIG_ENV',
    'default_ai_path',
    'default_junie_path',
]

# ============================================================================
# Types and Constants
# ============================================================================

AI_MCP_CONFIG_ENV = 'DI_EFFECT_AI_MCP_CONFIG'
JUNIE_MCP_CONFIG_ENV = 'DI_EFFECT_JUNIE_MCP_CONFIG'

# ============================================================================
# Public API
# ============================================================================


def default_ai_path() -> str:
    """Return the default AI Assistant MCP config path.

    Returns:
        str: Environment override when configured, otherwise the default AI MCP config path.
    """
    env_override = os.environ.get(AI_MCP_CONFIG_ENV, '').strip()
    if env_override:
        return env_override
    return os.path.join(os.path.expanduser('~'), '.ai', 'mcp', 'mcp.json')


def default_junie_path() -> str:
    """Return the default Junie MCP config path.

    Returns:
        str: Environment override when configured, otherwise the default Junie MCP config path.
    """
    env_override = os.environ.get(JUNIE_MCP_CONFIG_ENV, '').strip()
    if env_override:
        return env_override
    return os.path.join(os.path.expanduser('~'), '.junie', 'mcp', 'mcp.json')
