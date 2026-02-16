"""Decorator helpers for validation."""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Callable

from di_effect_core.result.core import Failure
from di_effect_core.result.core import Result
from di_effect_core.result.core import Success
from di_effect_core.validation import ValidationReport
from di_effect_core.wrapping import wraps_async_or_sync

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'validated',
]

# ============================================================================
# Types and Constants
# ============================================================================

Validator = Callable[[Any], ValidationReport]

# ============================================================================
# Public API
# ============================================================================


def validated(
    validator: Validator,
) -> Callable[[Callable[..., Any]], Callable[..., Result[ValidationReport, Any]]]:
    """Wrap a function and return Result based on validator output."""

    def decorator(func: Callable[..., Any]) -> Callable[..., Result[ValidationReport, Any]]:
        async def async_handler(*args: Any, **kwargs: Any) -> Result[ValidationReport, Any]:
            value = await func(*args, **kwargs)
            report = validator(value)
            if report.ok:
                return Success(value)
            return Failure(report)

        def sync_handler(*args: Any, **kwargs: Any) -> Result[ValidationReport, Any]:
            value = func(*args, **kwargs)
            report = validator(value)
            if report.ok:
                return Success(value)
            return Failure(report)

        return wraps_async_or_sync(
            func,
            async_handler=async_handler,
            sync_handler=sync_handler,
            feature='validators.validated',
        )

    return decorator
