"""Injection marker types.

Responsibility: Define Inject and Param markers so behavior stays consistent.
Usage: Use in type hints for injected and runtime params.
Boundary: No parsing or resolution logic.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Generic

from di_effect_core.types import T

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'Inject',
    'Param',
]

# ============================================================================
# Public API
# ============================================================================


class Inject(Generic[T]):
    """Explicit DI dependency marker."""


class Param(Generic[T]):
    """Explicit runtime parameter marker (not injected)."""
