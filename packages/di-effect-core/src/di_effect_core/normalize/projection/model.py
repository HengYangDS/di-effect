"""Declarative projection field model.

Responsibility: define reusable field specs for pure mapping projection.
Usage: import when declaring projection schemas in read-model and control-plane code.
Boundary: no projection execution, mapping coercion, domain semantics, IO, or mutation policy.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Callable
from typing import Iterable
from typing import Optional
from typing import Tuple

import di_effect_compat.runtime.attrs as attrs

# ============================================================================
# Types and Constants
# ============================================================================

MISSING = object()
_Normalizer = Callable[[object], object]

# ============================================================================
# Definition Support
# ============================================================================


def _field_key(value: object) -> str:
    token = str(value or '').strip()
    if not token:
        raise ValueError('projection field key cannot be empty')
    return token


# ============================================================================
# Public API
# ============================================================================


@attrs.frozen
class ProjectionField:
    """One declarative field projection."""

    key: str = attrs.field(converter=lambda value: _field_key(value))  # noqa: PLW0108
    source: object = MISSING
    normalizer: _Normalizer = lambda value: value
    default: object = MISSING
    omit_empty: bool = False


def projection_field(
    key: str,
    source: object = MISSING,
    *,
    normalizer: Optional[_Normalizer] = None,
    default: object = MISSING,
    omit_empty: bool = False,
) -> ProjectionField:
    """Return one field projection spec."""
    return ProjectionField(
        key=key,
        source=source,
        normalizer=normalizer or _identity,
        default=default,
        omit_empty=omit_empty,
    )


def projection_fields(
    keys: Iterable[str],
    *,
    normalizer: Optional[_Normalizer] = None,
    default: object = MISSING,
    omit_empty: bool = False,
) -> Tuple[ProjectionField, ...]:
    """Return same-shaped field projection specs for a group of output keys."""
    return tuple(
        projection_field(
            key,
            normalizer=normalizer,
            default=default,
            omit_empty=omit_empty,
        )
        for key in keys
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _identity(value: object) -> object:
    return value
