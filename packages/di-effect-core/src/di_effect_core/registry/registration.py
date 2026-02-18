"""Registry registration records.

Responsibility: Define immutable registration data so behavior stays consistent.
Usage: Use to store dependency factories and scope.
Boundary: No registry mutation or IO.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Callable

from di_effect_compat import attrs
from di_effect_core.registry.scope import Scope

# ============================================================================
# Exports
# ============================================================================

__all__ = ['Registration']

# ============================================================================
# Public API
# ============================================================================


@attrs.frozen
class Registration:
    """Immutable registration record."""

    factory: Callable
    scope: Scope
    version: int
