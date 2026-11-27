"""Core Result operations for the result basics example."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.result.base import Result
from di_effect_core.result.outcomes import Failure
from di_effect_core.result.outcomes import Success

# ============================================================================
# Public API
# ============================================================================


def divide(a: float, b: float) -> Result[str, float]:
    """Return Success(a / b), or Failure when b is zero."""
    if b == 0:
        return Failure(error="Division by zero")
    return Success(value=a / b)


def parse_int(value: str) -> Result[str, int]:
    """Return Success(int(value)), or Failure when parsing fails."""
    try:
        return Success(value=int(value.strip()))
    except ValueError:
        return Failure(error=f'Cannot parse "{value}" as integer')
