"""Convergence-volume metric records.

Responsibility: define immutable records emitted by convergence-volume collection.
Usage: import from collection, issue evaluation, summary rendering, CLI, and tests.
Boundary: data contracts only; no git inspection, budget policy, or report rendering.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Tuple

from di_effect_compat.runtime.attrs import field
from di_effect_compat.runtime.attrs import frozen

# ============================================================================
# Public API
# ============================================================================


@frozen
class OwnerVolume:
    """Convergence-volume metrics for one semantic owner."""

    owner: str
    files: int
    added: int
    removed: int
    net: int


@frozen
class VolumeSnapshot:
    """Convergence-volume metrics for one diff window."""

    base_ref: str
    files: int
    added: int
    removed: int
    net: int
    owners: Tuple[OwnerVolume, ...] = field(factory=tuple, converter=tuple)
