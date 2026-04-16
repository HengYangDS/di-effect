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

from di_effect_compat.map_backend import MapBackend as PMap
from di_effect_core.result.base import Result
from di_effect_core.result.outcomes import Failure
from di_effect_core.result.outcomes import Success
from di_effect_core.types import E
from di_effect_core.types import T

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'map_or',
    'map_or_else',
    'apply',
    'zip',
    'zip_with',
    'swap',
    'ensure',
]

# ============================================================================
# Types and Constants
# ============================================================================

F = TypeVar('F', bound=Exception)
U = TypeVar('U')
V = TypeVar('V')

# ============================================================================
# Public API
# ============================================================================


def map_or(result: Result[E, T], default: U, f: Callable[[T], U]) -> U:
    """Map a success value or return a default.

    Args:
        result (Result[E, T]): Result to inspect.
        default (U): Default value for failures.
        f (Callable[[T], U]): Mapping function for successes.

    Returns:
        U: Mapped success value or the default.
    """
    if isinstance(result, Success):
        success = cast('Success[E, T]', result)
        return f(success.value)
    return default


def map_or_else(
    result: Result[E, T],
    default: Callable[[], U],
    f: Callable[[T], U],
) -> U:
    """Map a success value or compute a fallback.

    Args:
        result (Result[E, T]): Result to inspect.
        default (Callable[[], U]): Callable producing a fallback value.
        f (Callable[[T], U]): Mapping function for successes.

    Returns:
        U: Mapped success value or the fallback.
    """
    if isinstance(result, Success):
        success = cast('Success[E, T]', result)
        return f(success.value)
    return default()


def apply(
    func_result: Result[E, Callable[[T], U]],
    value_result: Result[E, T],
) -> Result[E, U]:
    """Apply a success function Result to a success value Result.

    Args:
        func_result (Result[E, Callable[[T], U]]): Result containing a callable.
        value_result (Result[E, T]): Result containing an input value.

    Returns:
        Result[E, U]: Result containing the applied value or the first failure.

    Notes:
        Merges tracing and audit metadata across inputs.
    """
    if isinstance(func_result, Failure):
        return cast('Result[E, U]', func_result)
    func_success = cast('Success[E, Callable[[T], U]]', func_result)
    if isinstance(value_result, Failure):
        tracing, audit = _merge_meta(
            func_success.tracing_context,
            func_success.audit_metadata,
            value_result.tracing_context,
            value_result.audit_metadata,
        )
        return cast(
            'Result[E, U]',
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
        'Result[E, U]',
        Result.success(
            func_success.value(value_success.value),
            tracing=tracing,
            audit=audit,
        ),
    )


def zip(left: Result[E, T], right: Result[E, U]) -> Result[E, Tuple[T, U]]:  # noqa: A001
    """Combine two Results into a tuple when both succeed.

    Args:
        left (Result[E, T]): First Result.
        right (Result[E, U]): Second Result.

    Returns:
        Result[E, Tuple[T, U]]: Success with a tuple or the first failure encountered.

    Notes:
        Merges tracing and audit metadata across inputs.
    """
    if isinstance(left, Failure):
        return cast('Result[E, Tuple[T, U]]', left)
    left_success = cast('Success[E, T]', left)
    if isinstance(right, Failure):
        tracing, audit = _merge_meta(
            left_success.tracing_context,
            left_success.audit_metadata,
            right.tracing_context,
            right.audit_metadata,
        )
        return cast(
            'Result[E, Tuple[T, U]]',
            Result.failure(right.error, tracing=tracing, audit=audit),
        )
    right_success = cast('Success[E, U]', right)
    tracing, audit = _merge_meta(
        left_success.tracing_context,
        left_success.audit_metadata,
        right_success.tracing_context,
        right_success.audit_metadata,
    )
    return cast(
        'Result[E, Tuple[T, U]]',
        Result.success(
            (left_success.value, right_success.value),
            tracing=tracing,
            audit=audit,
        ),
    )


def zip_with(
    left: Result[E, T],
    right: Result[E, U],
    f: Callable[[T, U], V],
) -> Result[E, V]:
    """Combine two Results with a mapping function.

    Args:
        left (Result[E, T]): First Result.
        right (Result[E, U]): Second Result.
        f (Callable[[T, U], V]): Function applied to the success values.

    Returns:
        Result[E, V]: Result containing the mapped value or the first failure.
    """
    zipped = zip(left, right)
    if isinstance(zipped, Failure):
        return cast('Result[E, V]', zipped)
    zipped_success = cast('Success[E, Tuple[T, U]]', zipped)
    left_value, right_value = zipped_success.value
    return cast(
        'Result[E, V]',
        Result.success(
            f(left_value, right_value),
            tracing=_as_metadata(zipped_success.tracing_context),
            audit=_as_metadata(zipped_success.audit_metadata),
        ),
    )


def swap(result: Result[E, F]) -> Result[F, E]:
    """Swap success and failure values.

    Args:
        result (Result[E, F]): Result to invert.

    Returns:
        Result[F, E]: Failure becomes Success and Success becomes Failure.

    Notes:
        Preserves tracing and audit metadata.
    """
    if isinstance(result, Success):
        return cast(
            'Result[F, E]',
            Result.failure(
                result.value,
                tracing=_as_metadata(result.tracing_context),
                audit=_as_metadata(result.audit_metadata),
            ),
        )
    failure = cast('Failure[E, F]', result)
    return cast(
        'Result[F, E]',
        Result.success(
            failure.error,
            tracing=_as_metadata(failure.tracing_context),
            audit=_as_metadata(failure.audit_metadata),
        ),
    )


def ensure(
    result: Result[E, T],
    predicate: Callable[[T], bool],
    error_factory: Callable[[T], F],
) -> Result[F, T]:
    """Convert a success into a failure when a predicate fails.

    Args:
        result (Result[E, T]): Result to inspect.
        predicate (Callable[[T], bool]): Predicate to validate success values.
        error_factory (Callable[[T], F]): Factory for the failure error.

    Returns:
        Result[F, T]: Success when predicate passes, otherwise Failure.
    """
    if isinstance(result, Failure):
        return cast('Result[F, T]', result)
    success = cast('Success[E, T]', result)
    if predicate(success.value):
        return cast('Result[F, T]', success)
    return cast(
        'Result[F, T]',
        Result.failure(
            error_factory(success.value),
            tracing=_as_metadata(success.tracing_context),
            audit=_as_metadata(success.audit_metadata),
        ),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _merge(left: PMap[str, object], right: PMap[str, object]) -> PMap[str, object]:
    """Merge two maps.

    Args:
        left (PMap[str, object]): Input left.
        right (PMap[str, object]): Input right.

    Returns:
        PMap[str, object]: Computed result.
    """
    return left.update(right)


def _merge_meta(
    left_tracing: PMap[str, object],
    left_audit: PMap[str, object],
    right_tracing: PMap[str, object],
    right_audit: PMap[str, object],
) -> Tuple[Mapping[str, object], Mapping[str, object]]:
    """Merge tracing and audit metadata maps.

    Args:
        left_tracing (PMap[str, object]): Left tracing metadata.
        left_audit (PMap[str, object]): Left audit metadata.
        right_tracing (PMap[str, object]): Right tracing metadata.
        right_audit (PMap[str, object]): Right audit metadata.

    Returns:
        Tuple[Mapping[str, object], Mapping[str, object]]: Merged tracing and audit metadata.
    """
    tracing = _as_metadata(_merge(left_tracing, right_tracing))
    audit = _as_metadata(_merge(left_audit, right_audit))
    return tracing, audit


def _as_metadata(value: PMap[str, object]) -> Mapping[str, object]:
    """Cast a persistent metadata map to the Result factory input type.

    Args:
        value (PMap[str, object]): Persistent metadata map.

    Returns:
        Mapping[str, object]: Metadata mapping accepted by Result factories.
    """
    return cast(Mapping[str, object], value)
