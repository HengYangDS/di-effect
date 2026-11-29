"""Result inspection helpers.

Responsibility: Provide side-effect inspection on Result values so call sites stay consistent.
Usage: Use to observe success/failure without altering Result.
Boundary: No IO or effect execution.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable

from di_effect_core.result.base import Result
from di_effect_core.result.outcomes import Failure
from di_effect_core.result.outcomes import Success

# ============================================================================
# Public API
# ============================================================================


def inspect_success[E, T](result: Result[E, T], f: Callable[[T], None]) -> Result[E, T]:
    """Invoke a callback when the Result is a success."""
    if isinstance(result, Success):
        f(result.value)
    return result


def inspect_failure[E, T](result: Result[E, T], f: Callable[[E], None]) -> Result[E, T]:
    """Invoke a callback when the Result is a failure."""
    if isinstance(result, Failure):
        f(result.error)
    return result
