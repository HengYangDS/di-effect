"""Safe execution helpers for Result.

Responsibility: Wrap execution and capture failures into Result so behavior stays consistent.
Usage: Use when converting exceptions into Result values.
Boundary: No side effects beyond wrapping.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Awaitable
from collections.abc import Callable
from collections.abc import Mapping
from typing import cast

from di_effect_core.result.base import Result
from di_effect_core.result.outcomes import Failure
from di_effect_core.result.outcomes import Success
from di_effect_core.runtime.wrapping import wraps
from di_effect_core.types import T

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_SAFE_EXCEPTIONS: tuple[type[Exception], ...] = (
    ArithmeticError,
    AttributeError,
    KeyError,
    LookupError,
    OSError,
    RuntimeError,
    TypeError,
    ValueError,
)

# ============================================================================
# Public API
# ============================================================================


def attempt(fn: Callable[..., T], *args: object, **kwargs: object) -> Result[Exception, T]:
    """Run a function and capture exceptions as Failure."""
    try:
        return Success(fn(*args, **kwargs))
    except DEFAULT_SAFE_EXCEPTIONS as exc:
        return Failure(exc)


async def attempt_async(
    fn: Callable[..., Awaitable[T]], *args: object, **kwargs: object
) -> Result[Exception, T]:
    """Await a function's result and capture exceptions as Failure, by the rule of `attempt`."""
    try:
        return Success(await fn(*args, **kwargs))
    except DEFAULT_SAFE_EXCEPTIONS as exc:
        return Failure(exc)


def safe[F: Exception, T](
    exceptions: tuple[type[F], ...] | None = None,
) -> Callable[[Callable[..., T]], Callable[..., Result[F, T]]]:
    """Decorator that captures exceptions as Failure."""
    exc_types = cast("tuple[type[F], ...]", exceptions or DEFAULT_SAFE_EXCEPTIONS)

    def decorator(fn: Callable[..., T]) -> Callable[..., Result[F, T]]:
        @wraps(fn, feature="result.safe")
        def wrapper(*args: object, **kwargs: object) -> Result[F, T]:
            try:
                return Success(fn(*args, **kwargs))
            except exc_types as exc:
                return Failure(exc)

        return cast("Callable[..., Result[F, T]]", wrapper)

    return decorator


def map_safe[F: Exception, T, U](
    result: Result[F, T],
    fn: Callable[[T], U],
    exceptions: tuple[type[F], ...] | None = None,
) -> Result[F, U]:
    """Map a Result value with exception capture."""
    if isinstance(result, Failure):
        return cast("Result[F, U]", result)
    exc_types = cast("tuple[type[F], ...]", exceptions or DEFAULT_SAFE_EXCEPTIONS)
    try:
        return result.map(fn)
    except exc_types as exc:
        return cast(
            "Result[F, U]",
            Result.failure(
                exc,
                tracing=cast("Mapping[str, object]", result.tracing_context),
                audit=cast("Mapping[str, object]", result.audit_metadata),
            ),
        )


def flat_map_safe[F: Exception, T, U](
    result: Result[F, T],
    fn: Callable[[T], Result[F, U]],
    exceptions: tuple[type[F], ...] | None = None,
) -> Result[F, U]:
    """Flat-map a Result value with exception capture."""
    if isinstance(result, Failure):
        return cast("Result[F, U]", result)
    exc_types = cast("tuple[type[F], ...]", exceptions or DEFAULT_SAFE_EXCEPTIONS)
    try:
        return result.flat_map(fn)
    except exc_types as exc:
        return cast(
            "Result[F, U]",
            Result.failure(
                exc,
                tracing=cast("Mapping[str, object]", result.tracing_context),
                audit=cast("Mapping[str, object]", result.audit_metadata),
            ),
        )
