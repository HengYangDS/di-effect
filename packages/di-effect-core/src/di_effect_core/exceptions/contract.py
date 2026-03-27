"""Contract-related exception types.

Responsibility: Define errors for contract violations so failures stay explicit.
Usage: Raise when internal contracts are broken.
Boundary: No logging or formatting side effects.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.exceptions.base import Error

# ============================================================================
# Exports
# ============================================================================

__all__ = ['ContractError']

# ============================================================================
# Public API
# ============================================================================


class ContractError(Error):
    """Contract violation (version mismatch, etc.).

    Attributes:
        default_code: Default structured error code for contract violations.
    """

    default_code = 'DI-CONTRACT-001'
