"""Character normalization helpers.

Responsibility: Validate single-character string values so inputs stay safe.
Usage: Use when validating single-character fields.
Boundary: No policy or IO.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'normalize_char',
    'normalize_optional_char',
]

# ============================================================================
# Public API
# ============================================================================


def normalize_char(value: object, *, field: str = 'char') -> str:
    """Normalize a single-character string value.

    Args:
        value: Value to normalize (string or string-coercible).
        field: Field name used in error messages.

    Returns:
        Single-character string.

    Raises:
        ValueError: If the value is None or not a single character.
    """
    if value is None:
        raise ValueError(f'{field} cannot be None')
    text = value if isinstance(value, str) else str(value)
    if len(text) != 1:
        raise ValueError(f'{field} must be a single character')
    return text


def normalize_optional_char(value: object, *, field: str = 'char') -> Optional[str]:
    """Normalize a single-character string or return None.

    Args:
        value: Value to normalize (string or string-coercible).
        field: Field name used in error messages.

    Returns:
        Single-character string or None when missing.

    Raises:
        ValueError: If provided and not a single character.
    """
    if value is None:
        return None
    return normalize_char(value, field=field)
