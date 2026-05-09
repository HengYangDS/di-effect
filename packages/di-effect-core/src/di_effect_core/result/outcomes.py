"""Result outcome types.

Responsibility: Define Success and Failure variants so behavior stays consistent.
Usage: Construct with Result.success or Result.failure.
Boundary: No IO or effect execution.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import TYPE_CHECKING
from typing import Mapping
from typing import Union

from typing_extensions import final

import di_effect_compat.runtime.attrs as attrs
from di_effect_compat.runtime.map_backend import MapBackend
from di_effect_core.result.base import Result
from di_effect_core.types import E
from di_effect_core.types import T

# ============================================================================
# Type Checking
# ============================================================================

if TYPE_CHECKING:

    @final
    class Success(Result[E, T]):
        """Successful Result."""

        value: T

        def __init__(
            self,
            value: T,
            *,
            tracing_context: Union[Mapping[str, object], MapBackend[str, object]] = ...,
            audit_metadata: Union[Mapping[str, object], MapBackend[str, object]] = ...,
        ) -> None:
            """Initialize a successful Result."""
            ...

    @final
    class Failure(Result[E, T]):
        """Failed Result."""

        error: E

        def __init__(
            self,
            error: E,
            *,
            tracing_context: Union[Mapping[str, object], MapBackend[str, object]] = ...,
            audit_metadata: Union[Mapping[str, object], MapBackend[str, object]] = ...,
        ) -> None:
            """Initialize a failed Result."""
            ...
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
            """Successful Result."""

            value: T = attrs.field()

        @final
        @attrs.frozen
        class Failure(Result[E, T]):
            """Failed Result."""

            error: E = attrs.field()

# ============================================================================
# Types and Constants
# ============================================================================

Result._sealed = True
