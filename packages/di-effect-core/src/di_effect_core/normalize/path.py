"""Path-like normalization helpers.

Responsibility: Normalize dotted names and path segments so inputs stay canonical.
Usage: Use when validating dotted identifiers.
Boundary: No policy or IO.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Sequence

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'normalize_dotted_name',
    'normalize_path',
]

# ============================================================================
# Public API
# ============================================================================


def normalize_dotted_name(value: object, *, field: str) -> str:
    """Normalize a dotted identifier into canonical form.

    Args:
        value (object): Input value to normalize.
        field (str): Field name used in error messages.

    Returns:
        str: Canonical dotted identifier.

    Raises:
        TypeError: If the value is not a string.
        ValueError: If the normalized value is empty.
    """
    if not isinstance(value, str):
        raise TypeError(f'{field} must be a string')
    parts = [segment.strip() for segment in value.split('.') if segment.strip()]
    canonical = '.'.join(parts)
    if not canonical:
        raise ValueError(f'{field} cannot be empty')
    return canonical


def normalize_path(path: Sequence[str], *, field: str) -> str:
    """Normalize a sequence of path segments into dotted form.

    Args:
        path (Sequence[str]): Sequence of path segments.
        field (str): Field name used in error messages.

    Returns:
        str: Canonical dotted identifier.

    Raises:
        TypeError: If any segment is not a string.
        ValueError: If the normalized value is empty.
    """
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
