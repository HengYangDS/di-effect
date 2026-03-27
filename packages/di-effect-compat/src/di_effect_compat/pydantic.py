"""Pydantic compatibility helpers.

Responsibility: normalize pydantic v1/v2 access and validation behavior.
Usage: used by adapters and config loaders to avoid version-specific branching.
Boundary: no model definitions or side effects.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Callable
from typing import Mapping
from typing import Sequence
from typing import Tuple
from typing import Type
from typing import cast

from di_effect_compat.optional import optional

# ============================================================================
# Dependency Guard
# ============================================================================

_PYDANTIC_V1 = optional('pydantic', '<2')
_PYDANTIC_V2 = optional('pydantic', '>=2')
_PYDANTIC_ANY = optional('pydantic')

PYDANTIC_V1 = _PYDANTIC_V1
PYDANTIC_V2 = _PYDANTIC_V2
PYDANTIC_ANY = _PYDANTIC_ANY

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'PYDANTIC_V1',
    'PYDANTIC_V2',
    'PYDANTIC_ANY',
    'normalize_pydantic_errors',
    'resolve_model_validator',
    'resolve_pydantic_error',
]

# ============================================================================
# Public API
# ============================================================================


def resolve_pydantic_error(pydantic_module: Any) -> Type[Exception]:
    """Return the pydantic ValidationError type when available.

    Args:
        pydantic_module (Any): Imported pydantic module.

    Returns:
        Type[Exception]: ValidationError type when present, otherwise ValueError.
    """
    return cast(Type[Exception], getattr(pydantic_module, 'ValidationError', ValueError))


def normalize_pydantic_errors(error: Exception) -> Sequence[Mapping[str, Any]]:
    """Return normalized pydantic errors list (if available).

    Args:
        error (Exception): Pydantic validation error.

    Returns:
        Sequence[Mapping[str, Any]]: Normalized error mappings (may be empty).
    """
    errors_method = getattr(error, 'errors', None)
    if callable(errors_method):
        try:
            errors = list(errors_method())
        except (AttributeError, RuntimeError, TypeError, ValueError):
            return ()
        return [entry for entry in errors if isinstance(entry, Mapping)]
    return ()


def resolve_model_validator(model_cls: Any) -> Tuple[str, Callable[[Mapping[str, Any]], Any]]:
    """Return the validator callable and version label for a pydantic model.

    Args:
        model_cls (Any): Pydantic model class.

    Returns:
        Tuple[str, Callable[[Mapping[str, Any]], Any]]: Version label and validator callable.

    Raises:
        AttributeError: When the model lacks model_validate or parse_obj.
    """
    if hasattr(model_cls, 'model_validate'):
        return 'v2', model_cls.model_validate
    if hasattr(model_cls, 'parse_obj'):
        return 'v1', model_cls.parse_obj
    raise AttributeError('Pydantic model must define model_validate or parse_obj')
