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


def _resolve_op_ts(event: Mapping[str, object]) -> str:
    """Resolve op ts."""
    for key in ('op_ts', 'source_ts', 'ts'):
        value = event.get(key)
        if value:
            return str(value)
    raise ValueError('cdc event missing op_ts/source_ts')


def _coerce_int(value: object, default: int = 0) -> int:
    """Internal helper for coerce int."""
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
