"""Result inspection helpers.

Responsibility: Provide side-effect inspection on Result values so call sites stay consistent.
Usage: Use to observe success/failure without altering Result.
Boundary: No IO or effect execution.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Callable

from di_effect_core.result.base import Result
from di_effect_core.result.outcomes import Failure
from di_effect_core.result.outcomes import Success
from di_effect_core.types import E
from di_effect_core.types import T

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'inspect_success',
    'inspect_failure',
]

# ============================================================================
# Public API
# ============================================================================


def inspect_success(result: Result[E, T], f: Callable[[T], None]) -> Result[E, T]:
    """Invoke a callback when the Result is a success.

    Args:
        result (Result[E, T]): Result to inspect.
        f (Callable[[T], None]): Callback invoked with the success value.

    Returns:
        Result[E, T]: The original Result.
    """
    if isinstance(result, Success):
        f(result.value)
    return result


def inspect_failure(result: Result[E, T], f: Callable[[E], None]) -> Result[E, T]:
    """Invoke a callback when the Result is a failure.

    Args:
        result (Result[E, T]): Result to inspect.
        f (Callable[[E], None]): Callback invoked with the error value.

    Returns:
        Result[E, T]: The original Result.
    """
    if isinstance(result, Failure):
        f(result.error)
    return result
