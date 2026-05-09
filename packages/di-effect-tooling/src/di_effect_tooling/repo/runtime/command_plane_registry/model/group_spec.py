"""Command-plane group spec model.

Responsibility: define the immutable command-group registry model.
Usage: import from the command-plane catalog and CLI composition surfaces.
Boundary: group model only; command specs and constants live in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Tuple

from di_effect_compat.runtime.attrs import frozen

# ============================================================================
# Public API
# ============================================================================


@frozen
class CommandPlaneGroupSpec:
    """One canonical public command group."""

    path: Tuple[str, ...]
    help: str
