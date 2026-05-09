"""Optional dependency error.

Responsibility: Define errors for optional dependency resolution so failures stay explicit.
Usage: Raise when optional dependency fails to resolve.
Boundary: No logging or formatting side effects.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.exceptions.foundation.base import Error

# ============================================================================
# Exceptions
# ============================================================================


class DependencyError(Error):
    """Optional dependency resolution error."""

    default_code = 'DI-OPT-001'
