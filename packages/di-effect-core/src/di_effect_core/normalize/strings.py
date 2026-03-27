"""String normalization helpers.

Responsibility: Normalize string inputs into canonical forms so inputs stay canonical.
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
    """Normalize a required, non-empty string.

    Args:
        value (object): Value to normalize.
        field (str): Field name used in error messages.
        lower (bool): Whether to lowercase the normalized value.

    Returns:
        str: Normalized string.

    Raises:
        ValueError: If the value is not a non-empty string.
    """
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
    """Normalize an optional string value.

    Args:
        value (object): Value to normalize.
        field (str): Field name used in error messages.
        lower (bool): Whether to lowercase the normalized value.

    Returns:
        Optional[str]: Normalized string, or None if missing or empty.

    Raises:
        TypeError: If the value is not a string.
    """
    if value is None:
        return None
    if not isinstance(value, str):
        raise TypeError(f'{field} must be a string')
    normalized = value.strip()
    if not normalized:
        return None
    return normalized.lower() if lower else normalized
