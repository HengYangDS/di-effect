"""Client registry for MCP configs."""

# ============================================================================
# Imports
# ============================================================================

import os
from typing import Dict
from typing import List
from typing import Optional

# ============================================================================
# Helpers
# ============================================================================


def _default_ai_path() -> str:
    """Return the default AI Assistant MCP config path."""
    return os.path.join(os.path.expanduser('~'), '.ai', 'mcp', 'mcp.json')


def _default_junie_path() -> str:
    """Return the default Junie MCP config path."""
    return os.path.join(os.path.expanduser('~'), '.junie', 'mcp', 'mcp.json')


def _default_client_specs() -> Dict[str, Dict[str, str]]:
    """Return the default client registry."""
    return {
        'junie': {
            'key': 'junie',
            'label': 'Junie',
            'config_path': _default_junie_path(),
        },
        'ai': {
            'key': 'ai',
            'label': 'AI Assistant',
            'config_path': _default_ai_path(),
        },
    }


def _resolve_clients(
    value: Optional[str],
    *,
    skip_ai: bool = False,
    overrides: Optional[Dict[str, str]] = None,
) -> List[Dict[str, str]]:
    """Resolve selected client specs with optional overrides."""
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


def _parse_clients(value: Optional[str]) -> List[str]:
    """Parse a comma-separated client list."""
    if not value:
        return []
    return [token.strip() for token in value.split(',') if token.strip()]
