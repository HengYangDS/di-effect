"""Scope-related exception types.

Responsibility: Define errors for invalid scope usage so failures stay explicit.
Usage: Raise when scope operations are invalid.
Boundary: No logging or formatting side effects.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.exceptions.base import Error

# ============================================================================
# Exports
# ============================================================================

__all__ = ['InvalidScopeError']

# ============================================================================
# Public API
# ============================================================================


class InvalidScopeError(Error):
    """Invalid scope usage.

    Attributes:
        default_code: Default structured error code for invalid scope operations.
    """

    default_code = 'DI-SCOPE-001'
