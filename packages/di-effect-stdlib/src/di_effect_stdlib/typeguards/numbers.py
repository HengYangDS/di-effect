"""Numeric type guard helpers.

Responsibility: Provide numeric-focused type guards and predicates so call sites stay consistent.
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
    """Return True when object is an int (excluding bool).

    Args:
        obj (Any): Object to inspect.

    Returns:
        TypeGuard[int]: True when obj is an int and not a bool.
    """
    return _is_non_bool_instance(obj, int)


def is_true_float(obj: Any) -> TypeGuard[float]:
    """Return True when object is a float (excluding bool).

    Args:
        obj (Any): Object to inspect.

    Returns:
        TypeGuard[float]: True when obj is a float and not a bool.
    """
    return _is_non_bool_instance(obj, float)


def is_numeric(obj: Any) -> TypeGuard[Union[int, float]]:
    """Return True when object is numeric (int or float, excluding bool).

    Args:
        obj (Any): Object to inspect.

    Returns:
        TypeGuard[Union[int, float]]: True when obj is an int or float (not bool).
    """
    return _is_non_bool_instance(obj, (int, float))


def has_fractional_part(num: Union[int, float]) -> bool:
    """Return True when a number has a fractional part.

    Args:
        num (Union[int, float]): Numeric value to inspect.

    Returns:
        bool: True when the value has a fractional component.
    """
    if is_true_int(num):
        return False
    return num != int(num)


def is_valid_bool_int(value: int) -> bool:
    """Return True when an int is valid for bool conversion.

    Args:
        value (int): Integer value to check.

    Returns:
        bool: True when value is 0 or 1.
    """
    return value in VALID_BOOL_INTS


def is_valid_bool_float(value: float) -> bool:
    """Return True when a float is valid for bool conversion.

    Args:
        value (float): Float value to check.

    Returns:
        bool: True when value is 0.0 or 1.0.
    """
    return value in VALID_BOOL_FLOATS
