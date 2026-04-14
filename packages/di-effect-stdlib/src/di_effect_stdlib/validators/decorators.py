"""Validation decorators.

Responsibility: Provide decorators to enforce validation rules.
Usage: Use to annotate functions with validation behavior.
Boundary: No schema registry integration.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Callable

from di_effect_core.diagnostics.validation import ValidationReport
from di_effect_core.result.base import Result
from di_effect_core.result.outcomes import Failure
from di_effect_core.result.outcomes import Success
from di_effect_core.runtime.wrapping import wraps_async_or_sync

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
    """Wrap a function and return Result based on validator output.

    Args:
        validator (Validator): Validator applied to the wrapped function result.

    Returns:
        Callable[[Callable[..., Any]], Callable[..., Result[ValidationReport, Any]]]: Decorator that validates results.
    """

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
