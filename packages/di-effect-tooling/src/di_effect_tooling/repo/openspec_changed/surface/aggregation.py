"""OpenSpec changed-surface aggregation primitives."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable
from collections.abc import Sequence
from typing import TypeVar

# ============================================================================
# Types and Constants
# ============================================================================

_T = TypeVar('_T')

# ============================================================================
# Public API
# ============================================================================


def flatten_values[T](groups: Iterable[Sequence[T]]) -> tuple[T, ...]:
    """Return one tuple containing the values from multiple ordered groups."""
    values = []
    for group in groups:
        values.extend(group)
    return tuple(values)
