"""Packaging compatibility wrappers for version parsing helpers.

Responsibility: Centralize packaging imports behind the compat boundary.
Usage: Import version/specifier helpers from here instead of packaging directly.
Boundary: No dependency policy or version resolution logic.
"""

from importlib import import_module
from typing import Any
from typing import cast

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'SpecifierSet',
    'Version',
]

# ============================================================================
# Private Helpers
# ============================================================================


def _load_packaging_module(module_name: str) -> Any:
    """Import a packaging module or raise an explicit ImportError.

    Args:
        module_name (str): Fully qualified packaging module name.

    Returns:
        Any: Imported packaging module.

    Raises:
        ImportError: If the requested packaging module is not installed.
    """
    try:
        return cast(Any, import_module(module_name))
    except ImportError as exc:
        raise ImportError('packaging is required for dependency version checks') from exc


# ============================================================================
# Module State
# ============================================================================

_specifiers = _load_packaging_module('packaging.specifiers')
_version = _load_packaging_module('packaging.version')

SpecifierSet = _specifiers.SpecifierSet
Version = _version.Version
