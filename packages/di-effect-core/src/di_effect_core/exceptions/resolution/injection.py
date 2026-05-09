"""Injection-related exception types.

Responsibility: Define errors for injection/runtime failures so failures stay explicit.
Usage: Raise when injection fails.
Boundary: No logging or formatting side effects.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.exceptions.foundation.base import Error

# ============================================================================
# Exceptions
# ============================================================================


class InjectionError(Error):
    """Injection/runtime error."""

    default_code = 'DI-INJECT-001'
