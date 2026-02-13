"""Safe execution helpers for Result."""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Callable
from typing import Tuple
from typing import Type
from typing import TypeVar
from typing import cast

from di_effect_core.result.core import Failure
from di_effect_core.result.core import Result
from di_effect_core.result.core import Success
from di_effect_core.types import T
from di_effect_core.wrapping import wraps

__all__ = [
    'attempt',
    'safe',
    'map_safe',
    'flat_map_safe',
]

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


def attempt(fn: Callable[..., T], *args: Any, **kwargs: Any) -> Result[Exception, T]:
    """Run function and capture exceptions as Failure."""
    try:
        return Success(fn(*args, **kwargs))
    except DEFAULT_SAFE_EXCEPTIONS as exc:
        return Failure(exc)


def safe(
    exceptions: Tuple[Type[F], ...] = DEFAULT_SAFE_EXCEPTIONS,
) -> Callable[[Callable[..., T]], Callable[..., Result[F, T]]]:
    """Decorator to capture exceptions as Failure."""
    def decorator(fn: Callable[..., T]) -> Callable[..., Result[F, T]]:
        @wraps(fn, feature='result.safe')
        def wrapper(*args: Any, **kwargs: Any) -> Result[F, T]:
            try:
                return Success(fn(*args, **kwargs))
            except exceptions as exc:
                return Failure(exc)
        return wrapper
    return decorator


def map_safe(
    result: Result[F, T],
    fn: Callable[[T], U],
    exceptions: Tuple[Type[F], ...] = DEFAULT_SAFE_EXCEPTIONS,
) -> Result[F, U]:
    """Map with exception capture."""
    if isinstance(result, Failure):
        return cast(Result[F, U], result)
    try:
        return result.map(fn)
    except exceptions as exc:
        return Failure(
            exc,
            tracing_context=result.tracing_context,
            audit_metadata=result.audit_metadata,
        )


def flat_map_safe(
    result: Result[F, T],
    fn: Callable[[T], Result[F, U]],
    exceptions: Tuple[Type[F], ...] = DEFAULT_SAFE_EXCEPTIONS,
) -> Result[F, U]:
    """Flat map with exception capture."""
    if isinstance(result, Failure):
        return cast(Result[F, U], result)
    try:
        return result.flat_map(fn)
    except exceptions as exc:
        return Failure(
            exc,
            tracing_context=result.tracing_context,
            audit_metadata=result.audit_metadata,
        )
