"""Result outcome types.

Responsibility: Define Success and Failure variants so behavior stays consistent.
Usage: Construct with Result.success or Result.failure.
Boundary: No IO or effect execution.
"""

# ============================================================================
# Imports
# ============================================================================

from typing_extensions import final

from di_effect_compat import attrs
from di_effect_core.result.base import Result
from di_effect_core.types import E
from di_effect_core.types import T

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'Success',
    'Failure',
]

# ============================================================================
# Public API
# ============================================================================


@final
@attrs.frozen
class Success(Result[E, T]):
    """Successful Result."""

    value: T = attrs.field()


@final
@attrs.frozen
class Failure(Result[E, T]):
    """Failed Result."""

    error: E = attrs.field()


# ============================================================================
# Module State
# ============================================================================

Result._sealed = True
