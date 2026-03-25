"""Cachetools compatibility wrapper for cache backends.

Responsibility: Centralize cachetools imports behind the compat boundary.
Usage: Import cache classes from here instead of importing cachetools directly.
Boundary: No cache policy or runtime configuration.
"""

# ============================================================================
# Imports
# ============================================================================

import importlib
from typing import Any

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


def _load_cachetools() -> Any:
    """Import the cachetools module or raise an explicit ImportError.

    Returns:
        Any: Imported cachetools module.

    Raises:
        ImportError: If cachetools is not installed.
    """
    try:
        return importlib.import_module('cachetools')
    except ImportError as exc:
        raise ImportError('cachetools is required for caching features') from exc


# ============================================================================
# Module State
# ============================================================================

_cachetools = _load_cachetools()

LFUCache = _cachetools.LFUCache
LRUCache = _cachetools.LRUCache
TTLCache = _cachetools.TTLCache
