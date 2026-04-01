"""Packaging compatibility wrappers for version parsing helpers.

Responsibility: Centralize packaging imports behind the compat boundary.
Usage: Import version/specifier helpers from here instead of packaging directly.
Boundary: No dependency policy or version resolution logic.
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
    'SpecifierSet',
    'Version',
]

# ============================================================================
# Private Helpers
# ============================================================================


def _load_packaging_exports() -> Tuple[Any, Any]:
    """Return packaging public exports or raise one explicit ImportError."""
    try:
        specifiers = import_module('packaging.specifiers')
        version = import_module('packaging.version')
    except ImportError as exc:
        raise ImportError('packaging is required for dependency version checks') from exc
    return specifiers.SpecifierSet, version.Version


# ============================================================================
# Module State
# ============================================================================

SpecifierSet, Version = _load_packaging_exports()
