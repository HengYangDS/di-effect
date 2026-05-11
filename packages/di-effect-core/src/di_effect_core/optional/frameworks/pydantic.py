"""Pydantic optional-integration helpers.

Responsibility: Normalize pydantic v1/v2 access behind dependency-free helpers.
Usage: Import from stdlib or validators when bridging optional pydantic models.
Boundary: No direct pydantic import or dependency ownership.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Callable
from typing import Mapping
from typing import Sequence
from typing import Tuple
from typing import Type
from typing import cast

# ============================================================================
# Public API
# ============================================================================


def resolve_pydantic_error(pydantic_module: object) -> Type[Exception]:
    """Return the pydantic ValidationError type when available."""
    return cast(Type[Exception], getattr(pydantic_module, 'ValidationError', ValueError))


def normalize_pydantic_errors(error: Exception) -> Sequence[Mapping[str, object]]:
    """Return normalized pydantic errors list when available."""
    errors_method = getattr(error, 'errors', None)
    if callable(errors_method):
        try:
            errors = list(errors_method())
        except (AttributeError, RuntimeError, TypeError, ValueError):
            return ()
        return [entry for entry in errors if isinstance(entry, Mapping)]
    return ()


def resolve_model_validator(
    model_cls: object,
) -> Tuple[str, Callable[[Mapping[str, object]], object]]:
    """Return the validator callable and version label for a pydantic model."""
    model_validate = getattr(model_cls, 'model_validate', None)
    if callable(model_validate):
        return 'v2', cast(Callable[[Mapping[str, object]], object], model_validate)
    parse_obj = getattr(model_cls, 'parse_obj', None)
    if callable(parse_obj):
        return 'v1', cast(Callable[[Mapping[str, object]], object], parse_obj)
    raise AttributeError('Pydantic model must define model_validate or parse_obj')
