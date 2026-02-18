"""Delimiter normalization helpers.

Responsibility: Validate and normalize delimiter strings.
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
    """Validate and normalize delimiter strings."""
    if not isinstance(value, str):
        raise TypeError(f'{field} must be a string')
    if not value:
        raise ValueError(f'{field} cannot be empty')
    if len(value) > MAX_DELIMITER_LENGTH:
        raise ValueError(f'{field} length exceeds {MAX_DELIMITER_LENGTH}')
    return value
