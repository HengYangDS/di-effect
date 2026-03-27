"""Lazy-object-proxy compatibility wrapper for deferred values.

Responsibility: Centralize lazy-object-proxy imports behind the compat boundary.
Usage: Import Proxy from here instead of importing lazy_object_proxy directly.
Boundary: No lazy resolution policy or proxy customization.
"""

from importlib import import_module
from typing import Any
from typing import cast

# ============================================================================
# Exports
# ============================================================================

__all__ = ['Proxy']

# ============================================================================
# Private Helpers
# ============================================================================


def _load_lazy_object_proxy() -> Any:
    """Import lazy_object_proxy or raise an explicit ImportError.

    Returns:
        Any: Imported lazy_object_proxy module.

    Raises:
        ImportError: If lazy_object_proxy is not installed.
    """
    try:
        return cast(Any, import_module('lazy_object_proxy'))
    except ImportError as exc:
        raise ImportError('lazy_object_proxy is required for lazy dependency support') from exc


# ============================================================================
# Module State
# ============================================================================

_lazy_object_proxy = _load_lazy_object_proxy()

Proxy = _lazy_object_proxy.Proxy
