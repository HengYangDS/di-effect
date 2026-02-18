"""Numeric type guard helpers.

Responsibility: Provide numeric-focused type guards and predicates.
Usage: Use when validating numeric inputs.
Boundary: No parsing or conversion.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Union

from typing_extensions import TypeGuard

from di_effect_stdlib.constants.bools import VALID_BOOL_FLOATS
from di_effect_stdlib.constants.bools import VALID_BOOL_INTS
from di_effect_stdlib.typeguards._shared import _is_non_bool_instance

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'is_true_int',
    'is_true_float',
    'is_numeric',
    'has_fractional_part',
    'is_valid_bool_int',
    'is_valid_bool_float',
]

# ============================================================================
# Public API
# ============================================================================


def is_true_int(obj: Any) -> TypeGuard[int]:
    """Check if object is an int (excluding bool)."""
    return _is_non_bool_instance(obj, int)


def is_true_float(obj: Any) -> TypeGuard[float]:
    """Check if object is a float (excluding bool)."""
    return _is_non_bool_instance(obj, float)


def is_numeric(obj: Any) -> TypeGuard[Union[int, float]]:
    """Check if object is numeric (int or float, excluding bool)."""
    return _is_non_bool_instance(obj, (int, float))


def has_fractional_part(num: Union[int, float]) -> bool:
    """Check if number has fractional part."""
    if is_true_int(num):
        return False
    return num != int(num)


def is_valid_bool_int(value: int) -> bool:
    """Check if int value is valid for bool conversion (0 or 1)."""
    return value in VALID_BOOL_INTS


def is_valid_bool_float(value: float) -> bool:
    """Check if float value is valid for bool conversion (0.0 or 1.0)."""
    return value in VALID_BOOL_FLOATS
