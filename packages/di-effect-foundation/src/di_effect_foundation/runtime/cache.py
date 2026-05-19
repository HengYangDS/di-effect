"""Cache helpers for pure functions.

Responsibility: Provide stdlib cache primitives through the foundation surface.
Usage: Use for memoizing small, pure function results.
Boundary: No cache eviction policy beyond stdlib wrappers.
"""

# ============================================================================
# Imports
# ============================================================================

from functools import cache  # noqa: F401
from functools import cached_property  # noqa: F401
