"""Registry registration records.

Responsibility: Define immutable registration data so behavior stays consistent.
Usage: Use to store dependency factories and scope.
Boundary: No registry mutation or IO.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable

import di_effect_foundation.runtime.attrs as attrs
from di_effect_core.registry.scope import Scope

# ============================================================================
# Public API
# ============================================================================


@attrs.frozen
class Registration:
    """Immutable registration record."""

    factory: Callable
    scope: Scope
    version: int
