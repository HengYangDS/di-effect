"""Normalization helpers shared across packages."""

# ============================================================================
# Imports
# ============================================================================

from typing import Iterable
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_core.constants import MAX_DELIMITER_LENGTH

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'normalize_non_empty_str',
    'normalize_optional_str',
    'normalize_str_sequence',
    'normalize_choice',
    'normalize_dotted_name',
    'normalize_path',
    'normalize_delimiter',
    'normalize_char',
    'normalize_optional_char',
]

# ============================================================================
# Public API
# ============================================================================


def normalize_non_empty_str(
    value: object,
    *,
    field: str,
    lower: bool = False,
) -> str:
    if not isinstance(value, str) or not value:
        raise ValueError(f'{field} must be a non-empty string')
    normalized = value.strip()
    if not normalized:
        raise ValueError(f'{field} must be a non-empty string')
    return normalized.lower() if lower else normalized


def normalize_optional_str(
    value: object,
    *,
    field: str,
    lower: bool = False,
) -> Optional[str]:
    if value is None:
        return None
    if not isinstance(value, str):
        raise TypeError(f'{field} must be a string')
    normalized = value.strip()
    if not normalized:
        return None
    return normalized.lower() if lower else normalized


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


def normalize_dotted_name(value: object, *, field: str) -> str:
    if not isinstance(value, str):
        raise TypeError(f'{field} must be a string')
    parts = [segment.strip() for segment in value.split('.') if segment.strip()]
    canonical = '.'.join(parts)
    if not canonical:
        raise ValueError(f'{field} cannot be empty')
    return canonical


def normalize_path(path: Sequence[str], *, field: str) -> str:
    parts = []
    for segment in path:
        if not isinstance(segment, str):
            raise TypeError(f'{field} segments must be strings')
        stripped = segment.strip()
        if stripped:
            parts.append(stripped)
    canonical = '.'.join(parts)
    if not canonical:
        raise ValueError(f'{field} cannot be empty')
    return canonical


def normalize_delimiter(value: object, *, field: str = 'delimiter') -> str:
    """Validate and normalize delimiter strings."""
    if not isinstance(value, str):
        raise TypeError(f'{field} must be a string')
    if not value:
        raise ValueError(f'{field} cannot be empty')
    if len(value) > MAX_DELIMITER_LENGTH:
        raise ValueError(
            f'{field} length exceeds {MAX_DELIMITER_LENGTH}'
        )
    return value


def normalize_char(value: object, *, field: str = 'char') -> str:
    """Validate a single-character string."""
    if value is None:
        raise ValueError(f'{field} cannot be None')
    text = value if isinstance(value, str) else str(value)
    if len(text) != 1:
        raise ValueError(f'{field} must be a single character')
    return text


def normalize_optional_char(value: object, *, field: str = 'char') -> Optional[str]:
    """Validate a single-character string, returning None when absent."""
    if value is None:
        return None
    return normalize_char(value, field=field)
