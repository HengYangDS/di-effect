"""MCP client registry helpers.

Responsibility: Provide default MCP client config paths and selection rules.
Usage: Call resolve_clients or default_*_path in MCP setup flows.
Boundary: Returns path strings only; no filesystem mutation.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from typing import Dict
from typing import List
from typing import Optional

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'default_ai_path',
    'default_junie_path',
    'resolve_clients',
]

# ============================================================================
# Public API
# ============================================================================


def default_ai_path() -> str:
    """Return the default AI Assistant MCP config path.

    Returns:
        str: Default MCP config path for AI Assistant.
    """
    return os.path.join(os.path.expanduser('~'), '.ai', 'mcp', 'mcp.json')


def default_junie_path() -> str:
    """Return the default Junie MCP config path.

    Returns:
        str: Default MCP config path for Junie.
    """
    return os.path.join(os.path.expanduser('~'), '.junie', 'mcp', 'mcp.json')


def resolve_clients(
    value: Optional[str],
    *,
    skip_ai: bool = False,
    overrides: Optional[Dict[str, str]] = None,
) -> List[Dict[str, str]]:
    """Resolve selected client specs with optional overrides.

    Args:
        value (Optional[str]): Comma-separated client list.
        skip_ai (bool): Whether to drop the AI client.
        overrides (Optional[Dict[str, str]]): Client config path overrides.

    Returns:
        List[Dict[str, str]]: Resolved client specs.
    """
    registry = _default_client_specs()
    selected = _parse_clients(value)
    if not selected:
        selected = list(registry.keys())
    if skip_ai and 'ai' in selected:
        selected = [name for name in selected if name != 'ai']
    resolved = []
    overrides = overrides or {}
    for name in selected:
        if name not in registry:
            continue
        spec = dict(registry[name])
        if name in overrides:
            spec['config_path'] = overrides[name]
        resolved.append(spec)
    return resolved


# ============================================================================
# Private Helpers
# ============================================================================


def _default_client_specs() -> Dict[str, Dict[str, str]]:
    """Return the default client registry.

    Returns:
        Dict[str, Dict[str, str]]: Client registry mapping.

    Notes:
        Private helper.
    """
    return {
        'junie': {
            'key': 'junie',
            'label': 'Junie',
            'config_path': default_junie_path(),
        },
        'ai': {
            'key': 'ai',
            'label': 'AI Assistant',
            'config_path': default_ai_path(),
        },
    }


def _parse_clients(value: Optional[str]) -> List[str]:
    """Parse a comma-separated client list.

    Args:
        value (Optional[str]): Comma-separated client list.

    Returns:
        List[str]: Parsed client names.

    Notes:
        Private helper.
    """
    if not value:
        return []
    return [token.strip() for token in value.split(',') if token.strip()]
