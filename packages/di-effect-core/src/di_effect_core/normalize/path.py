"""Path-like normalization helpers.

Responsibility: Normalize dotted names and path segments.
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
