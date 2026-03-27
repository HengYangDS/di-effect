"""Pluggy compatibility wrapper for hook integrations.

Responsibility: Centralize pluggy imports behind the compat boundary.
Usage: Import hook markers and plugin manager types from here.
Boundary: No hook registration or plugin policy.
"""

from importlib import import_module
from typing import Any
from typing import cast

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'HookimplMarker',
    'HookspecMarker',
    'PluginManager',
]

# ============================================================================
# Private Helpers
# ============================================================================


def _load_pluggy() -> Any:
    """Import pluggy or raise an explicit ImportError.

    Returns:
        Any: Imported pluggy module.

    Raises:
        ImportError: If pluggy is not installed.
    """
    try:
        return cast(Any, import_module('pluggy'))
    except ImportError as exc:
        raise ImportError('pluggy is required for hook integrations') from exc


# ============================================================================
# Module State
# ============================================================================

_pluggy = _load_pluggy()

HookimplMarker = _pluggy.HookimplMarker
HookspecMarker = _pluggy.HookspecMarker
PluginManager = _pluggy.PluginManager
