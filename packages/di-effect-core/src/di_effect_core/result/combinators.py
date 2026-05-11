"""Result combinator helpers.

Responsibility: Provide combinators for mapping and zipping results so call sites stay consistent.
Usage: Use to compose Result values functionally.
Boundary: No IO or effect execution.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Callable
from typing import Mapping
from typing import Tuple
from typing import TypeVar
from typing import cast

from di_effect_compat.runtime.map_backend import MapBackend
from di_effect_core.result.base import Result
from di_effect_core.result.outcomes import Failure
from di_effect_core.result.outcomes import Success
from di_effect_core.types import E
from di_effect_core.types import T

# ============================================================================
# Types and Constants
# ============================================================================

_F = TypeVar('_F', bound=Exception)
_U = TypeVar('_U')
_V = TypeVar('_V')

# ============================================================================
# Public API
# ============================================================================


def map_or(result: Result[E, T], default: _U, f: Callable[[T], _U]) -> _U:
    """Map a success value or return a default."""
    if isinstance(result, Success):
        return f(cast(T, result.value))
    return default


def map_or_else(
    result: Result[E, T],
    default: Callable[[], _U],
    f: Callable[[T], _U],
) -> _U:
    """Map a success value or compute a fallback."""
    if isinstance(result, Success):
        return f(cast(T, result.value))
    return default()


def apply(
    func_result: Result[E, Callable[[T], _U]],
    value_result: Result[E, T],
) -> Result[E, _U]:
    """Apply a success function Result to a success value Result.

    Notes:
        Merges tracing and audit metadata across inputs.
    """
    if isinstance(func_result, Failure):
        return cast(Result[E, _U], func_result)
    func_success = cast(Success[E, Callable[[T], _U]], func_result)
    if isinstance(value_result, Failure):
        tracing, audit = _merge_meta(
            func_success.tracing_context,
            func_success.audit_metadata,
            value_result.tracing_context,
            value_result.audit_metadata,
        )
        return cast(
            Result[E, _U],
            Result.failure(value_result.error, tracing=tracing, audit=audit),
        )
    value_success = cast('Success[E, T]', value_result)
    tracing, audit = _merge_meta(
        func_success.tracing_context,
        func_success.audit_metadata,
        value_success.tracing_context,
        value_success.audit_metadata,
    )
    return cast(
        Result[E, _U],
        Result.success(
            func_success.value(value_success.value),
            tracing=tracing,
            audit=audit,
        ),
    )


def zip(left: Result[E, T], right: Result[E, _U]) -> Result[E, Tuple[T, _U]]:  # noqa: A001
    """Combine two Results into a tuple when both succeed.

    Notes:
        Merges tracing and audit metadata across inputs.
    """
    if isinstance(left, Failure):
        return cast(Result[E, Tuple[T, _U]], left)
    left_success = cast(Success[E, T], left)
    if isinstance(right, Failure):
        tracing, audit = _merge_meta(
            left_success.tracing_context,
            left_success.audit_metadata,
            right.tracing_context,
            right.audit_metadata,
        )
        return cast(
            Result[E, Tuple[T, _U]],
            Result.failure(right.error, tracing=tracing, audit=audit),
        )
    right_success = cast(Success[E, _U], right)
    tracing, audit = _merge_meta(
        left_success.tracing_context,
        left_success.audit_metadata,
        right_success.tracing_context,
        right_success.audit_metadata,
    )
    return cast(
        Result[E, Tuple[T, _U]],
        Result.success(
            (left_success.value, right_success.value),
            tracing=tracing,
            audit=audit,
        ),
    )


def zip_with(
    left: Result[E, T],
    right: Result[E, _U],
    f: Callable[[T, _U], _V],
) -> Result[E, _V]:
    """Combine two Results with a mapping function."""
    zipped = zip(left, right)
    if isinstance(zipped, Failure):
        return cast(Result[E, _V], zipped)
    zipped_success = cast(Success[E, Tuple[T, _U]], zipped)
    left_value, right_value = zipped_success.value
    return cast(
        Result[E, _V],
        Result.success(
            f(left_value, right_value),
            tracing=_as_metadata(zipped_success.tracing_context),
            audit=_as_metadata(zipped_success.audit_metadata),
        ),
    )


def swap(result: Result[E, _F]) -> Result[_F, E]:
    """Swap success and failure values.

    Notes:
        Preserves tracing and audit metadata.
    """
    if isinstance(result, Success):
        return cast(
            Result[_F, E],
            Result.failure(
                result.value,
                tracing=_as_metadata(result.tracing_context),
                audit=_as_metadata(result.audit_metadata),
            ),
        )
    failure = cast(Failure[E, _F], result)
    return cast(
        Result[_F, E],
        Result.success(
            failure.error,
            tracing=_as_metadata(failure.tracing_context),
            audit=_as_metadata(failure.audit_metadata),
        ),
    )


def ensure(
    result: Result[E, T],
    predicate: Callable[[T], bool],
    error_factory: Callable[[T], _F],
) -> Result[_F, T]:
    """Convert a success into a failure when a predicate fails."""
    if isinstance(result, Failure):
        return cast(Result[_F, T], result)
    success = cast(Success[E, T], result)
    if predicate(success.value):
        return cast(Result[_F, T], success)
    return cast(
        Result[_F, T],
        Result.failure(
            error_factory(success.value),
            tracing=_as_metadata(success.tracing_context),
            audit=_as_metadata(success.audit_metadata),
        ),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _merge(
    left: MapBackend[str, object], right: MapBackend[str, object]
) -> MapBackend[str, object]:
    """Merge two maps."""
    return left.update(right)


def _merge_meta(
    left_tracing: MapBackend[str, object],
    left_audit: MapBackend[str, object],
    right_tracing: MapBackend[str, object],
    right_audit: MapBackend[str, object],
) -> Tuple[Mapping[str, object], Mapping[str, object]]:
    """Merge tracing and audit metadata maps."""
    tracing = _as_metadata(_merge(left_tracing, right_tracing))
    audit = _as_metadata(_merge(left_audit, right_audit))
    return tracing, audit


def _as_metadata(value: MapBackend[str, object]) -> Mapping[str, object]:
    """Cast a persistent metadata map to the Result factory input type."""
    return cast(Mapping[str, object], value)
