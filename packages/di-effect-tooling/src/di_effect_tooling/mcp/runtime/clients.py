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
    'AI_MCP_CONFIG_ENV',
    'JUNIE_MCP_CONFIG_ENV',
    'available_client_names',
    'default_ai_path',
    'default_junie_path',
    'resolve_clients',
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
        str: Default MCP config path for AI Assistant.
    """
    env_override = os.environ.get(AI_MCP_CONFIG_ENV, '').strip()
    if env_override:
        return env_override
    return os.path.join(os.path.expanduser('~'), '.ai', 'mcp', 'mcp.json')


def default_junie_path() -> str:
    """Return the default Junie MCP config path.

    Returns:
        str: Default MCP config path for Junie.
    """
    env_override = os.environ.get(JUNIE_MCP_CONFIG_ENV, '').strip()
    if env_override:
        return env_override
    return os.path.join(os.path.expanduser('~'), '.junie', 'mcp', 'mcp.json')


def resolve_clients(
    value: Optional[str],
    *,
    skip_ai: bool = False,
    overrides: Optional[Dict[str, str]] = None,
    strict: bool = False,
) -> List[Dict[str, str]]:
    """Resolve selected client specs with optional overrides.

    Args:
        value (Optional[str]): Comma-separated client list.
        skip_ai (bool): Whether to drop the AI client.
        overrides (Optional[Dict[str, str]]): Client config path overrides.
        strict (bool): Raise for unknown client names when True.

    Returns:
        List[Dict[str, str]]: Resolved client specs.

    Raises:
        ValueError: If strict mode is enabled and unknown client names are provided.
    """
    registry = _default_client_specs()
    selected = _dedupe_clients(_parse_clients(value))
    if not selected:
        selected = list(registry.keys())
    if skip_ai and 'ai' in selected:
        selected = [name for name in selected if name != 'ai']
    unknown = [name for name in selected if name not in registry]
    if strict and unknown:
        allowed = ', '.join(sorted(registry.keys()))
        unknown_names = ', '.join(sorted(unknown))
        message = f'Unknown MCP clients: {unknown_names}. Allowed: {allowed}.'
        raise ValueError(message)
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


def available_client_names() -> List[str]:
    """Return supported client names.

    Returns:
        List[str]: Sorted client names.
    """
    return sorted(_default_client_specs().keys())


# ============================================================================
# Private Helpers
# ============================================================================


def _default_client_specs() -> Dict[str, Dict[str, str]]:
    """Return the default client registry.

    Returns:
        Dict[str, Dict[str, str]]: Client registry mapping.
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
    """
    if not value:
        return []
    return [token.strip() for token in value.split(',') if token.strip()]


def _dedupe_clients(names: List[str]) -> List[str]:
    """Return de-duplicated client names preserving order.

    Args:
        names (List[str]): Client name list.

    Returns:
        List[str]: De-duplicated names.
    """
    deduped: List[str] = []
    seen = set()
    for name in names:
        if name in seen:
            continue
        seen.add(name)
        deduped.append(name)
    return deduped
