"""Optional dependency error.

Responsibility: Define errors for optional dependency resolution so failures stay explicit.
Usage: Raise when optional dependency fails to resolve.
Boundary: No logging or formatting side effects.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.exceptions.base import Error

# ============================================================================
# Exports
# ============================================================================

__all__ = ['DependencyError']

# ============================================================================
# Public API
# ============================================================================


class DependencyError(Error):
    """Optional dependency resolution error.

    Attributes:
        default_code: Default structured error code for optional dependency failures.
    """

    default_code = 'DI-OPT-001'
