"""Registry registration records.

Responsibility: Define immutable registration data so behavior stays consistent.
Usage: Use to store dependency factories and scope.
Boundary: No registry mutation or IO.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Callable

import di_effect_compat.attrs as attrs  # noqa: PLR0402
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
    """Immutable registration record.

    Attributes:
        factory (Callable): Factory callable used to build the dependency value.
        scope (Scope): Lifecycle scope assigned to the registration.
        version (int): Registry version captured when the registration was stored.
    """

    factory: Callable
    scope: Scope
    version: int
