"""Result helper utilities.

Responsibility: Provide lightweight Result helpers.
Usage: Use for instance checks and small utilities.
Boundary: No IO or effect execution.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.result.outcomes import Failure
from di_effect_core.result.outcomes import Success

# ============================================================================
# Exports
# ============================================================================

__all__ = ['is_result_instance']

# ============================================================================
# Public API
# ============================================================================


def is_result_instance(value: object) -> bool:
    return type(value) in (Success, Failure)
