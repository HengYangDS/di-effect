"""Numeric token normalization helpers.

Responsibility: normalize permissive projection values into deterministic integer tokens.
Usage: import from read-model and projection code that accepts loosely typed numeric values.
Boundary: numeric coercion only; strict validation stays in policy/diagnostics layers.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional

from di_effect_core.normalize.numbers import normalize_int

# ============================================================================
# Public API
# ============================================================================


def int_token(value: object, *, default: int = 0) -> int:
    """Return one integer token with a deterministic fallback."""
    return normalize_int(value, default=default)


def non_negative_int_token(value: object, *, default: int = 0) -> int:
    """Return one integer token clamped to ``>= 0``."""
    normalized = int_token(value, default=default)
    return normalized if normalized > 0 else 0


def positive_int_token(value: object, *, default: int = 1) -> int:
    """Return one integer token clamped to ``>= 1``."""
    normalized = int_token(value, default=default)
    return normalized if normalized > 0 else 1


def optional_int_token(value: object) -> Optional[int]:
    """Return one integer token, or ``None`` when coercion fails."""
    if value is None:
        return None
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    if isinstance(value, (str, bytes, bytearray)):
        try:
            return int(value)
        except (TypeError, ValueError):
            return None
    return None
