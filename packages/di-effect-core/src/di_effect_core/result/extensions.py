"""Result extensions (ADR-024)."""

# ============================================================================
# Imports
# ============================================================================

from typing import Callable
from typing import Tuple
from typing import TypeVar
from typing import cast

from pyrsistent.typing import PMap

from di_effect_core.result.core import Failure
from di_effect_core.result.core import Result
from di_effect_core.result.core import Success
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
    'inspect_success',
    'inspect_failure',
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
    if isinstance(result, Success):
        return f(result.value)
    return default


def map_or_else(
    result: Result[E, T],
    default: Callable[[], U],
    f: Callable[[T], U],
) -> U:
    if isinstance(result, Success):
        return f(result.value)
    return default()


def apply(
    func_result: Result[E, Callable[[T], U]],
    value_result: Result[E, T],
) -> Result[E, U]:
    if isinstance(func_result, Failure):
        return func_result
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


def zip(left: Result[E, T], right: Result[E, U]) -> Result[E, Tuple[T, U]]:
    if isinstance(left, Failure):
        return left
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
    zipped = zip(left, right)
    if isinstance(zipped, Failure):
        return cast(Result[E, V], zipped)
    return Success(
        f(*zipped.value),
        tracing_context=zipped.tracing_context,
        audit_metadata=zipped.audit_metadata,
    )


def swap(result: Result[E, F]) -> Result[F, E]:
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
    if isinstance(result, Failure):
        return cast(Result[F, T], result)
    if predicate(result.value):
        return cast(Result[F, T], result)
    return Failure(
        error_factory(result.value),
        tracing_context=result.tracing_context,
        audit_metadata=result.audit_metadata,
    )


def inspect_success(result: Result[E, T], f: Callable[[T], None]) -> Result[E, T]:
    if isinstance(result, Success):
        f(result.value)
    return result


def inspect_failure(result: Result[E, T], f: Callable[[E], None]) -> Result[E, T]:
    if isinstance(result, Failure):
        f(result.error)
    return result


# ============================================================================
# Private Helpers
# ============================================================================


def _merge(left: PMap[str, object], right: PMap[str, object]) -> PMap[str, object]:
    return left.update(right)


def _merge_meta(
    left: Result[E, T],
    right: Result[E, U],
) -> Tuple[PMap[str, object], PMap[str, object]]:
    tracing = _merge(left.tracing_context, right.tracing_context)
    audit = _merge(left.audit_metadata, right.audit_metadata)
    return tracing, audit
