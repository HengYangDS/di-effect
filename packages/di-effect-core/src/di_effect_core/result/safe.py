"""Safe execution helpers for Result.

Responsibility: Wrap execution and capture failures into Result so behavior stays consistent.
Usage: Use when converting exceptions into Result values.
Boundary: No side effects beyond wrapping.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Callable
from typing import Mapping
from typing import Optional
from typing import Tuple
from typing import Type
from typing import TypeVar
from typing import cast

from di_effect_core.result.base import Result
from di_effect_core.result.outcomes import Failure
from di_effect_core.result.outcomes import Success
from di_effect_core.runtime.wrapping import wraps
from di_effect_core.types import T

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'attempt',
    'safe',
    'map_safe',
    'flat_map_safe',
]

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_SAFE_EXCEPTIONS: Tuple[Type[Exception], ...] = (
    ArithmeticError,
    AttributeError,
    KeyError,
    LookupError,
    OSError,
    RuntimeError,
    TypeError,
    ValueError,
)

F = TypeVar('F', bound=Exception)
U = TypeVar('U')

# ============================================================================
# Public API
# ============================================================================


def attempt(fn: Callable[..., T], *args: Any, **kwargs: Any) -> Result[Exception, T]:
    """Run a function and capture exceptions as Failure.

    Args:
        fn (Callable[..., T]): Callable to execute.
        *args (Any): Positional arguments for the callable.
        **kwargs (Any): Keyword arguments for the callable.

    Returns:
        Result[Exception, T]: Success with the return value or Failure with the exception.
    """
    try:
        return Success(fn(*args, **kwargs))
    except DEFAULT_SAFE_EXCEPTIONS as exc:
        return Failure(exc)


def safe(
    exceptions: Optional[Tuple[Type[F], ...]] = None,
) -> Callable[[Callable[..., T]], Callable[..., Result[F, T]]]:
    """Decorator that captures exceptions as Failure.

    Args:
        exceptions (Optional[Tuple[Type[F], ...]]): Optional exception types to capture.

    Returns:
        Callable[[Callable[..., T]], Callable[..., Result[F, T]]]: Decorator that wraps a callable into a Result-returning function.
    """
    exc_types = cast(Tuple[Type[F], ...], exceptions or DEFAULT_SAFE_EXCEPTIONS)

    def decorator(fn: Callable[..., T]) -> Callable[..., Result[F, T]]:
        @wraps(fn, feature='result.safe')
        def wrapper(*args: Any, **kwargs: Any) -> Result[F, T]:
            try:
                return Success(fn(*args, **kwargs))
            except exc_types as exc:
                return Failure(exc)

        return wrapper

    return decorator


def map_safe(
    result: Result[F, T],
    fn: Callable[[T], U],
    exceptions: Optional[Tuple[Type[F], ...]] = None,
) -> Result[F, U]:
    """Map a Result value with exception capture.

    Args:
        result (Result[F, T]): Result to map.
        fn (Callable[[T], U]): Mapping function for success values.
        exceptions (Optional[Tuple[Type[F], ...]]): Optional exception types to capture.

    Returns:
        Result[F, U]: Mapped Result or Failure when mapping raises.
    """
    if isinstance(result, Failure):
        return cast(Result[F, U], result)
    exc_types = cast(Tuple[Type[F], ...], exceptions or DEFAULT_SAFE_EXCEPTIONS)
    try:
        return result.map(fn)
    except exc_types as exc:
        return cast(
            Result[F, U],
            Result.failure(
                exc,
                tracing=cast(Mapping[str, object], result.tracing_context),
                audit=cast(Mapping[str, object], result.audit_metadata),
            ),
        )


def flat_map_safe(
    result: Result[F, T],
    fn: Callable[[T], Result[F, U]],
    exceptions: Optional[Tuple[Type[F], ...]] = None,
) -> Result[F, U]:
    """Flat-map a Result value with exception capture.

    Args:
        result (Result[F, T]): Result to flat-map.
        fn (Callable[[T], Result[F, U]]): Function returning a Result from a success value.
        exceptions (Optional[Tuple[Type[F], ...]]): Optional exception types to capture.

    Returns:
        Result[F, U]: Flattened Result or Failure when mapping raises.
    """
    if isinstance(result, Failure):
        return cast(Result[F, U], result)
    exc_types = cast(Tuple[Type[F], ...], exceptions or DEFAULT_SAFE_EXCEPTIONS)
    try:
        return result.flat_map(fn)
    except exc_types as exc:
        return cast(
            Result[F, U],
            Result.failure(
                exc,
                tracing=cast(Mapping[str, object], result.tracing_context),
                audit=cast(Mapping[str, object], result.audit_metadata),
            ),
        )
