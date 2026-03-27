"""Sequence normalization helpers.

Responsibility: Normalize iterable inputs into canonical sequences so inputs stay canonical.
Usage: Use when validating collections of strings.
Boundary: No policy or IO.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Iterable
from typing import Tuple

from di_effect_core.normalize.strings import normalize_non_empty_str

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'normalize_str_sequence',
    'normalize_choice',
]

# ============================================================================
# Public API
# ============================================================================


def normalize_str_sequence(
    values: Iterable[object],
    *,
    field: str,
    lower: bool = False,
) -> Tuple[str, ...]:
    """Normalize an iterable into a tuple of strings.

    Args:
        values (Iterable[object]): Iterable of values to normalize.
        field (str): Field name used in error messages.
        lower (bool): Whether to lowercase values.

    Returns:
        Tuple[str, ...]: Tuple of normalized strings.
    """
    normalized = []
    for value in values:
        normalized.append(normalize_non_empty_str(value, field=field, lower=lower))
    return tuple(normalized)


def normalize_choice(
    value: object,
    *,
    field: str,
    allowed: Iterable[str],
    lower: bool = True,
    missing_message: str = '',
    invalid_message: str = '',
) -> str:
    """Normalize and validate a choice value.

    Args:
        value (object): Value to validate.
        field (str): Field name used in error messages.
        allowed (Iterable[str]): Allowed normalized values.
        lower (bool): Whether to lowercase the input before validation.
        missing_message (str): Optional override for missing-value errors.
        invalid_message (str): Optional template for invalid values.

    Returns:
        str: Normalized choice value.

    Raises:
        ValueError: If the value is missing or not in the allowed set.
    """
    if not isinstance(value, str) or not value:
        message = missing_message or f'{field} must be a non-empty string'
        raise ValueError(message)

    normalized = value.strip()
    if not normalized:
        message = missing_message or f'{field} must be a non-empty string'
        raise ValueError(message)

    if lower:
        normalized = normalized.lower()

    allowed_set = set(allowed)
    if normalized not in allowed_set:
        if invalid_message:
            message = invalid_message.format(value=normalized)
        else:
            options = ', '.join(sorted(allowed_set))
            message = f'{field} must be one of: {options}'
        raise ValueError(message)
    return normalized
