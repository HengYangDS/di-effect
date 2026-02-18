"""String normalization helpers.

Responsibility: Normalize string inputs into canonical forms.
Usage: Use to validate and sanitize string values.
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
    'normalize_non_empty_str',
    'normalize_optional_str',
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
