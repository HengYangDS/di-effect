"""Safe execution helpers for Result.

Responsibility: Wrap execution and capture failures into Result so behavior stays consistent.
Usage: Use when converting exceptions into Result values.
Boundary: No side effects beyond wrapping.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable
from collections.abc import Mapping
from typing import TypeGuard
from typing import cast

from di_effect_core.exceptions.base import Error
from di_effect_core.result.base import Result
from di_effect_core.result.outcomes import Failure
from di_effect_core.result.outcomes import Success
from di_effect_core.runtime.wrapping import wraps

# ============================================================================
# Public API
# ============================================================================


def captured(
    exc: BaseException, exceptions: tuple[type[Exception], ...] | None = None
) -> TypeGuard[Exception]:
    """Return True when safe capture takes the exception.

    Without ``exceptions`` capture takes every ``Exception`` but the framework ``Error``, which
    reports a contract that the caller broke and so never enters a Result implicitly.
    """
    if exceptions is not None:
        return isinstance(exc, exceptions)
    return isinstance(exc, Exception) and not isinstance(exc, Error)


def attempt[T](
    fn: Callable[..., T],
    /,
    *args: object,
    exceptions: tuple[type[Exception], ...] | None = None,
    **kwargs: object,
) -> Result[Exception, T]:
    """Run a function and capture what `captured` takes as Failure."""
    try:
        return Success(fn(*args, **kwargs))
    except Exception as exc:
        if not captured(exc, exceptions):
            raise
        return Failure(exc)


def safe[F: Exception, **P, T](
    exceptions: tuple[type[F], ...] | None = None,
) -> Callable[[Callable[P, T]], Callable[P, Result[F, T]]]:
    """Decorator that captures what `captured` takes as Failure."""

    def decorator(fn: Callable[P, T]) -> Callable[P, Result[F, T]]:
        @wraps(fn, feature="result.safe")
        def wrapper(*args: P.args, **kwargs: P.kwargs) -> Result[F, T]:
            try:
                return Success(fn(*args, **kwargs))
            except Exception as exc:
                if not captured(exc, exceptions):
                    raise
                return Failure(cast("F", exc))

        return wrapper

    return decorator


def map_safe[F: Exception, T, U](
    result: Result[F, T],
    fn: Callable[[T], U],
    exceptions: tuple[type[F], ...] | None = None,
) -> Result[F, U]:
    """Map a Result value, capturing what `captured` takes."""
    if isinstance(result, Failure):
        return cast("Result[F, U]", result)
    try:
        return result.map(fn)
    except Exception as exc:
        if not captured(exc, exceptions):
            raise
        return cast("Result[F, U]", _failure_like(result, exc))


def flat_map_safe[F: Exception, T, U](
    result: Result[F, T],
    fn: Callable[[T], Result[F, U]],
    exceptions: tuple[type[F], ...] | None = None,
) -> Result[F, U]:
    """Flat-map a Result value, capturing what `captured` takes."""
    if isinstance(result, Failure):
        return cast("Result[F, U]", result)
    try:
        return result.flat_map(fn)
    except Exception as exc:
        if not captured(exc, exceptions):
            raise
        return cast("Result[F, U]", _failure_like(result, exc))


# ============================================================================
# Private Helpers
# ============================================================================


def _failure_like[E, T](result: Result[E, T], exc: Exception) -> Result[Exception, T]:
    """Return a Failure that keeps the tracing and audit metadata of ``result``."""
    return Result.failure(
        exc,
        tracing=cast("Mapping[str, object]", result.tracing_context),
        audit=cast("Mapping[str, object]", result.audit_metadata),
    )
