"""Registry registration records.

Responsibility: Define immutable registration data so behavior stays consistent.
Usage: Use to store dependency factories and scope.
Boundary: No registry mutation or IO.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable
from typing import Protocol

import attrs

from di_effect_core.registry.scope import Scope

# ============================================================================
# Public API
# ============================================================================


class ClassRegistration(Protocol):
    """Class registration callable that preserves its input class identity."""

    def __call__[T](self, cls: type[T], /) -> type[T]:
        """Register a class and return the same class."""
        ...


@attrs.frozen
class Registration:
    """Immutable registration record."""

    factory: Callable
    scope: Scope
    version: int
