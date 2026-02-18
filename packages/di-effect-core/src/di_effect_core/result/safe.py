"""Safe execution helpers for Result.

Responsibility: Wrap execution and capture failures into Result.
Usage: Use when converting exceptions into Result values.
Boundary: No side effects beyond wrapping.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Callable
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
    """Run function and capture exceptions as Failure."""
    try:
        return Success(fn(*args, **kwargs))
    except DEFAULT_SAFE_EXCEPTIONS as exc:
        return Failure(exc)


def safe(
    exceptions: Optional[Tuple[Type[F], ...]] = None,
) -> Callable[[Callable[..., T]], Callable[..., Result[F, T]]]:
    """Decorator to capture exceptions as Failure."""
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
    """Map with exception capture."""
    if isinstance(result, Failure):
        return cast(Result[F, U], result)
    exc_types = cast(Tuple[Type[F], ...], exceptions or DEFAULT_SAFE_EXCEPTIONS)
    try:
        return result.map(fn)
    except exc_types as exc:
        return Failure(
            exc,
            tracing_context=result.tracing_context,
            audit_metadata=result.audit_metadata,
        )


def flat_map_safe(
    result: Result[F, T],
    fn: Callable[[T], Result[F, U]],
    exceptions: Optional[Tuple[Type[F], ...]] = None,
) -> Result[F, U]:
    """Flat map with exception capture."""
    if isinstance(result, Failure):
        return cast(Result[F, U], result)
    exc_types = cast(Tuple[Type[F], ...], exceptions or DEFAULT_SAFE_EXCEPTIONS)
    try:
        return result.flat_map(fn)
    except exc_types as exc:
        return Failure(
            exc,
            tracing_context=result.tracing_context,
            audit_metadata=result.audit_metadata,
        )
