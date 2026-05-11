"""Contract-violation exception types.

Responsibility: Define errors for contract violations so failures stay explicit.
Usage: Raise when internal contracts are broken.
Boundary: No logging or formatting side effects.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.exceptions.foundation.base import Error

# ============================================================================
# Exceptions
# ============================================================================


class ContractError(Error):
    """Contract violation (version mismatch, etc.)."""

    default_code = 'DI-CONTRACT-001'
