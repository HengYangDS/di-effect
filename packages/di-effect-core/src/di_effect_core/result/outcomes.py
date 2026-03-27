"""Result outcome types.

Responsibility: Define Success and Failure variants so behavior stays consistent.
Usage: Construct with Result.success or Result.failure.
Boundary: No IO or effect execution.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import TYPE_CHECKING

from typing_extensions import final

import di_effect_compat.attrs as attrs  # noqa: PLR0402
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

if TYPE_CHECKING:

    @final
    @attrs.frozen
    class Success(Result[E, T]):
        """Successful Result.

        Attributes:
            value (T): Computed value carried by the success outcome.
        """

        value: T = attrs.field()

    @final
    @attrs.frozen
    class Failure(Result[E, T]):
        """Failed Result.

        Attributes:
            error (E): Failure payload carried by the result.
        """

        error: E = attrs.field()
else:
    _existing_success = globals().get('Success')
    _existing_failure = globals().get('Failure')

    if (
        isinstance(_existing_success, type)
        and isinstance(_existing_failure, type)
        and issubclass(_existing_success, Result)
        and issubclass(_existing_failure, Result)
    ):
        Success = _existing_success
        Failure = _existing_failure
    else:

        @final
        @attrs.frozen
        class Success(Result[E, T]):
            """Successful Result.

            Attributes:
                value (T): Computed value carried by the success outcome.
            """

            value: T = attrs.field()

        @final
        @attrs.frozen
        class Failure(Result[E, T]):
            """Failed Result.

            Attributes:
                error (E): Failure payload carried by the result.
            """

            error: E = attrs.field()

# ============================================================================
# Module State
# ============================================================================

Result._sealed = True
