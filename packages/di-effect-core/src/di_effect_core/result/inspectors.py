"""Result inspection helpers.

Responsibility: Provide side-effect inspection on Result values so call sites stay consistent.
Usage: Use to observe success/failure without altering Result.
Boundary: No IO or effect execution.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable
from typing import cast

from di_effect_core.result.base import Result
from di_effect_core.result.outcomes import Failure
from di_effect_core.result.outcomes import Success
from di_effect_core.types import E
from di_effect_core.types import T

# ============================================================================
# Public API
# ============================================================================


def inspect_success(result: Result[E, T], f: Callable[[T], None]) -> Result[E, T]:
    """Invoke a callback when the Result is a success."""
    if isinstance(result, Success):
        f(cast('T', result.value))
    return result


def inspect_failure(result: Result[E, T], f: Callable[[E], None]) -> Result[E, T]:
    """Invoke a callback when the Result is a failure."""
    if isinstance(result, Failure):
        f(cast('E', result.error))
    return result
