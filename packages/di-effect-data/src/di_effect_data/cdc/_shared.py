"""CDC shared helpers.

Responsibility: Provide internal helpers shared by CDC submodules.
Usage: Internal only; import within di_effect_data.cdc.
Boundary: Not part of the public API.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping

# ============================================================================
# Exports
# ============================================================================

__all__ = []

# ============================================================================
# Private Helpers
# ============================================================================


def _require_source_ts(event: Mapping[str, object]) -> str:
    """Require source timestamp.

    Args:
        event (Mapping[str, object]): CDC event mapping.

    Returns:
        str: Source timestamp string.

    Raises:
        ValueError: When source_ts is missing.
    """
    value = event.get('source_ts')
    if value:
        return str(value)
    raise ValueError('cdc event missing source_ts')


def _coerce_int(value: object, default: int = 0) -> int:
    """Coerce a value into an integer.

    Args:
        value (object): Value to coerce into an integer.
        default (int): Default integer returned when coercion fails.

    Returns:
        int: Coerced integer value.
    """
    if value is None:
        return default
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    if isinstance(value, str):
        try:
            return int(value)
        except ValueError:
            return default
    return default
