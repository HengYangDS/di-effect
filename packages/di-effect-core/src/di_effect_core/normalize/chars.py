"""Character normalization helpers.

Responsibility: Validate single-character string values.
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
