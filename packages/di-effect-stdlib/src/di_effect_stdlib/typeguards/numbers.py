"""Numeric type guard helpers.

Responsibility: Provide numeric-focused type guards and predicates so call sites stay consistent.
Usage: Use when validating numeric inputs.
Boundary: No parsing or conversion.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Union

from typing_extensions import TypeGuard

from di_effect_stdlib.constants.bools import VALID_BOOL_FLOATS
from di_effect_stdlib.constants.bools import VALID_BOOL_INTS
from di_effect_stdlib.typeguards.predicates import is_non_bool_instance

# ============================================================================
# Public API
# ============================================================================


def is_true_int(obj: object) -> TypeGuard[int]:
    """Return True when object is an int (excluding bool)."""
    return is_non_bool_instance(obj, int)


def is_true_float(obj: object) -> TypeGuard[float]:
    """Return True when object is a float (excluding bool)."""
    return is_non_bool_instance(obj, float)


def is_numeric(obj: object) -> TypeGuard[Union[int, float]]:
    """Return True when object is numeric (int or float, excluding bool)."""
    return is_non_bool_instance(obj, (int, float))


def has_fractional_part(num: Union[int, float]) -> bool:
    """Return True when a number has a fractional part."""
    if is_true_int(num):
        return False
    return num != int(num)


def is_valid_bool_int(value: int) -> bool:
    """Return True when an int is valid for bool conversion."""
    return value in VALID_BOOL_INTS


def is_valid_bool_float(value: float) -> bool:
    """Return True when a float is valid for bool conversion."""
    return value in VALID_BOOL_FLOATS
