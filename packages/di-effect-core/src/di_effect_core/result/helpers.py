"""Result helper utilities.

Responsibility: Provide lightweight Result helpers so call sites stay consistent.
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
    """Return True if the value is a Result outcome instance.

    Args:
        value (object): Value to inspect.

    Returns:
        bool: True when value is Success or Failure.
    """
    return type(value) in (Success, Failure)
