"""Injection-related exception types.

Responsibility: Define errors for injection/runtime failures so failures stay explicit.
Usage: Raise when injection fails.
Boundary: No logging or formatting side effects.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.exceptions.base import Error

# ============================================================================
# Exports
# ============================================================================

__all__ = ['InjectionError']

# ============================================================================
# Public API
# ============================================================================


class InjectionError(Error):
    """Injection/runtime error.

    Attributes:
        default_code: Default structured error code for injection failures.
    """

    default_code = 'DI-INJECT-001'
