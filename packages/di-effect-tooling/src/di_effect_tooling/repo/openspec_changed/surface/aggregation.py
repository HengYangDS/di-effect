"""OpenSpec changed-surface aggregation primitives."""

# ============================================================================
# Imports
# ============================================================================

from typing import Iterable
from typing import Sequence
from typing import Tuple
from typing import TypeVar

# ============================================================================
# Types and Constants
# ============================================================================

_T = TypeVar('_T')

# ============================================================================
# Public API
# ============================================================================


def flatten_values(groups: Iterable[Sequence[_T]]) -> Tuple[_T, ...]:
    """Return one tuple containing the values from multiple ordered groups."""
    values = []
    for group in groups:
        values.extend(group)
    return tuple(values)
