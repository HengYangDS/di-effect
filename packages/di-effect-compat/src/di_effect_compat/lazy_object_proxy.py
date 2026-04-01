"""Lazy-object-proxy compatibility wrapper for deferred values.

Responsibility: Centralize lazy-object-proxy imports behind the compat boundary.
Usage: Import Proxy from here instead of importing lazy_object_proxy directly.
Boundary: No lazy resolution policy or proxy customization.
"""

# ============================================================================
# Imports
# ============================================================================

from importlib import import_module
from typing import Any

# ============================================================================
# Exports
# ============================================================================

__all__ = ['Proxy']

# ============================================================================
# Private Helpers
# ============================================================================


def _load_proxy() -> Any:
    """Return lazy_object_proxy.Proxy or raise one explicit ImportError."""
    try:
        module = import_module('lazy_object_proxy')
    except ImportError as exc:
        raise ImportError('lazy_object_proxy is required for lazy dependency support') from exc
    return module.Proxy


# ============================================================================
# Module State
# ============================================================================

Proxy = _load_proxy()
