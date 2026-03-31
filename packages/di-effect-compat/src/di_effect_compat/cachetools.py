"""Cachetools compatibility wrapper for cache backends.

Responsibility: Centralize cachetools imports behind the compat boundary.
Usage: Import cache classes from here instead of importing cachetools directly.
Boundary: No cache policy or runtime configuration.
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
    'LFUCache',
    'LRUCache',
    'TTLCache',
]

# ============================================================================
# Private Helpers
# ============================================================================


def _load_cachetools_exports() -> Tuple[Any, Any, Any]:
    """Return cachetools public exports or raise one explicit ImportError."""
    try:
        module = import_module('cachetools')
    except ImportError as exc:
        raise ImportError('cachetools is required for caching features') from exc
    return module.LFUCache, module.LRUCache, module.TTLCache


# ============================================================================
# Module State
# ============================================================================

LFUCache, LRUCache, TTLCache = _load_cachetools_exports()
