"""Dependency/config authority normalization helpers.

Responsibility: normalize scalar and token values used by authority records.
Usage: import from dependency_config_authority record modules.
Boundary: normalization only; validation rules stay in semantic sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable

# ============================================================================
# Public API
# ============================================================================


def normalize_authority_text(value: object) -> str:
    """Return normalized dependency/config authority text."""
    return str(value or '').strip()


def normalize_authority_tokens(value: object) -> tuple[str, ...]:
    """Return normalized dependency/config authority tokens."""
    if value in (None, ''):
        return ()
    if isinstance(value, str):
        raw_values: Iterable[object] = (value,)
    elif isinstance(value, Iterable):
        raw_values = value
    else:
        raw_values = (value,)
    return tuple(
        token for token in (normalize_authority_text(item) for item in raw_values) if token
    )
