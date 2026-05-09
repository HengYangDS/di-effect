"""Runtime resolution depth exceptions.

Responsibility: Define failures for dependency resolution depth limits.
Usage: Raise when resolution stacks exceed configured safety bounds.
Boundary: Exception definitions only; resolution enforcement stays in injector modules.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional

from di_effect_core.exceptions.runtime._resource_limit import _ResourceLimitError

# ============================================================================
# Exceptions
# ============================================================================


class ResolutionDepthExceededError(_ResourceLimitError):
    """Raised when dependency resolution exceeds maximum depth."""

    def __init__(  # noqa: D107
        self,
        depth: int,
        limit: int,
        *,
        resolution_path: Optional[list] = None,
    ) -> None:
        resolution_path = resolution_path or []
        super().__init__(
            f'Resolution depth {depth} exceeds limit {limit}',
            limit_name='max_resolution_depth',
            limit_value=limit,
            actual_value=depth,
            context={'resolution_path': resolution_path},
        )
        self.depth = depth
        self.limit = limit
        self.resolution_path = resolution_path
