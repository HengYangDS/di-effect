"""Sequence normalization helpers.

Responsibility: Normalize iterable inputs into canonical sequences.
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
