"""Pluggy compatibility wrapper for hook integrations.

Responsibility: Centralize pluggy imports behind the compat boundary.
Usage: Import hook markers and plugin manager types from here.
Boundary: No hook registration or plugin policy.
"""

# ============================================================================
# Imports
# ============================================================================

from importlib import import_module
from typing import Any
from typing import Tuple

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


def _load_pluggy_exports() -> Tuple[Any, Any, Any]:
    """Return pluggy public exports or raise one explicit ImportError."""
    try:
        module = import_module('pluggy')
    except ImportError as exc:
        raise ImportError('pluggy is required for hook integrations') from exc
    return module.HookimplMarker, module.HookspecMarker, module.PluginManager


# ============================================================================
# Module State
# ============================================================================

HookimplMarker, HookspecMarker, PluginManager = _load_pluggy_exports()
