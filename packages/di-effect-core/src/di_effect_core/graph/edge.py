"""Dependency edge primitives.

Responsibility: Define directed dependency edges for graph kernels.
Usage: Use from graph construction and analysis modules.
Boundary: Data contract only; no graph traversal logic.
"""

# ============================================================================
# Imports
# ============================================================================

import di_effect_foundation.runtime.attrs as attrs
from di_effect_core.keys.core import DepKey

# ============================================================================
# Public API
# ============================================================================


@attrs.frozen
class DependencyEdge:
    """Directed edge between dependency keys."""

    dependency: DepKey
    lazy: bool = False
