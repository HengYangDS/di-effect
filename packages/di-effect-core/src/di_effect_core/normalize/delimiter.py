"""Delimiter normalization helpers.

Responsibility: Validate and normalize delimiter strings so inputs stay canonical.
Usage: Use when validating separators.
Boundary: No policy or IO.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.constants import MAX_DELIMITER_LENGTH

# ============================================================================
# Exports
# ============================================================================

__all__ = ['normalize_delimiter']

# ============================================================================
# Public API
# ============================================================================


def normalize_delimiter(value: object, *, field: str = 'delimiter') -> str:
    """Normalize a delimiter string value.

    Args:
        value (object): Value to validate as a delimiter.
        field (str): Field name used in error messages.

    Returns:
        str: Normalized delimiter string.

    Raises:
        TypeError: If the value is not a string.
        ValueError: If empty or exceeds the maximum length.
    """
    if not isinstance(value, str):
        raise TypeError(f'{field} must be a string')
    if not value:
        raise ValueError(f'{field} cannot be empty')
    if len(value) > MAX_DELIMITER_LENGTH:
        raise ValueError(f'{field} length exceeds {MAX_DELIMITER_LENGTH}')
    return value
