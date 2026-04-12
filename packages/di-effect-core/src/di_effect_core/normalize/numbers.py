"""Numeric normalization helpers.

Responsibility: Normalize scalar numeric inputs with deterministic fallbacks.
Usage: Import when modules need stable int/float coercion from mixed scalar values.
Boundary: No validation policy beyond local scalar normalization.
"""

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'normalize_float',
    'normalize_int',
]


def normalize_int(value: object, default: int = 0) -> int:
    """Normalize a scalar into an integer.

    Args:
        value (object): Raw scalar value.
        default (int): Fallback integer returned when parsing fails.

    Returns:
        int: Normalized integer value.
    """
    if value is None:
        return default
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
            return default
    return default


def normalize_float(value: object, default: float = 0.0) -> float:
    """Normalize a scalar into a float.

    Args:
        value (object): Raw scalar value.
        default (float): Fallback float returned when parsing fails.

    Returns:
        float: Normalized float value.
    """
    if value is None:
        return float(default)
    if isinstance(value, bool):
        return float(int(value))
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, (str, bytes, bytearray)):
        try:
            return float(value)
        except (TypeError, ValueError):
            return float(default)
    return float(default)
