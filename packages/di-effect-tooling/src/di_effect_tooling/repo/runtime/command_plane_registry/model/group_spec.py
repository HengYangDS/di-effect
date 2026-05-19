"""Command-plane group spec model.

Responsibility: define the immutable command-group registry model.
Usage: import from the command-plane catalog and CLI composition surfaces.
Boundary: group model only; command specs and constants live in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_foundation.runtime.attrs import frozen

# ============================================================================
# Public API
# ============================================================================


@frozen
class CommandPlaneGroupSpec:
    """One canonical public command group."""

    path: tuple[str, ...]
    help: str
