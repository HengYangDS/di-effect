"""Result combinator helpers.

Responsibility: Provide combinators for mapping and zipping results so call sites stay consistent.
Usage: Use to compose Result values functionally.
Boundary: No IO or effect execution.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Callable
from typing import Tuple
from typing import TypeVar
from typing import cast

from di_effect_core.collections.pmap import PMap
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
        result: Result to inspect.
        default: Default value for failures.
        f: Mapping function for successes.

    Returns:
        Mapped success value or the default.
    """
    if isinstance(result, Success):
        return f(result.value)
    return default


def map_or_else(
    result: Result[E, T],
    default: Callable[[], U],
    f: Callable[[T], U],
) -> U:
    """Map a success value or compute a fallback.

    Args:
        result: Result to inspect.
        default: Callable producing a fallback value.
        f: Mapping function for successes.

    Returns:
        Mapped success value or the fallback.
    """
    if isinstance(result, Success):
        return f(result.value)
    return default()


def apply(
    func_result: Result[E, Callable[[T], U]],
    value_result: Result[E, T],
) -> Result[E, U]:
    """Apply a success function Result to a success value Result.

    Args:
        func_result: Result containing a callable.
        value_result: Result containing an input value.

    Returns:
        Result containing the applied value or the first failure.

    Notes:
        Merges tracing and audit metadata across inputs.
    """
    if isinstance(func_result, Failure):
        return cast(Result[E, U], func_result)
    if isinstance(value_result, Failure):
        tracing = _merge(func_result.tracing_context, value_result.tracing_context)
        audit = _merge(func_result.audit_metadata, value_result.audit_metadata)
        return Failure(value_result.error, tracing_context=tracing, audit_metadata=audit)
    tracing, audit = _merge_meta(func_result, value_result)
    return Success(
        func_result.value(value_result.value),
        tracing_context=tracing,
        audit_metadata=audit,
    )


def zip(left: Result[E, T], right: Result[E, U]) -> Result[E, Tuple[T, U]]:  # noqa: A001
    """Combine two Results into a tuple when both succeed.

    Args:
        left: First Result.
        right: Second Result.

    Returns:
        Success with a tuple or the first failure encountered.

    Notes:
        Merges tracing and audit metadata across inputs.
    """
    if isinstance(left, Failure):
        return cast(Result[E, Tuple[T, U]], left)
    if isinstance(right, Failure):
        tracing = _merge(left.tracing_context, right.tracing_context)
        audit = _merge(left.audit_metadata, right.audit_metadata)
        return Failure(right.error, tracing_context=tracing, audit_metadata=audit)
    tracing, audit = _merge_meta(left, right)
    return Success((left.value, right.value), tracing_context=tracing, audit_metadata=audit)


def zip_with(
    left: Result[E, T],
    right: Result[E, U],
    f: Callable[[T, U], V],
) -> Result[E, V]:
    """Combine two Results with a mapping function.

    Args:
        left: First Result.
        right: Second Result.
        f: Function applied to the success values.

    Returns:
        Result containing the mapped value or the first failure.
    """
    zipped = zip(left, right)
    if isinstance(zipped, Failure):
        return cast(Result[E, V], zipped)
    return Success(
        f(*zipped.value),
        tracing_context=zipped.tracing_context,
        audit_metadata=zipped.audit_metadata,
    )


def swap(result: Result[E, F]) -> Result[F, E]:
    """Swap success and failure values.

    Args:
        result: Result to invert.

    Returns:
        Failure becomes Success and Success becomes Failure.

    Notes:
        Preserves tracing and audit metadata.
    """
    if isinstance(result, Success):
        return Failure(
            result.value,
            tracing_context=result.tracing_context,
            audit_metadata=result.audit_metadata,
        )
    return Success(
        result.error,
        tracing_context=result.tracing_context,
        audit_metadata=result.audit_metadata,
    )


def ensure(
    result: Result[E, T],
    predicate: Callable[[T], bool],
    error_factory: Callable[[T], F],
) -> Result[F, T]:
    """Convert a success into a failure when a predicate fails.

    Args:
        result: Result to inspect.
        predicate: Predicate to validate success values.
        error_factory: Factory for the failure error.

    Returns:
        Success when predicate passes, otherwise Failure.
    """
    if isinstance(result, Failure):
        return cast(Result[F, T], result)
    if predicate(result.value):
        return cast(Result[F, T], result)
    return Failure(
        error_factory(result.value),
        tracing_context=result.tracing_context,
        audit_metadata=result.audit_metadata,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _merge(left: PMap[str, object], right: PMap[str, object]) -> PMap[str, object]:
    """Merge two maps."""
    return left.update(right)


def _merge_meta(
    left: Result[E, T],
    right: Result[E, U],
) -> Tuple[PMap[str, object], PMap[str, object]]:
    """Merge meta."""
    tracing = _merge(left.tracing_context, right.tracing_context)
    audit = _merge(left.audit_metadata, right.audit_metadata)
    return tracing, audit
