"""Memmap runtime dependency helpers.

Responsibility: Resolve optional runtime dependencies for memmap support.
Usage: Use to require numpy when memmap is enabled.
Boundary: Does not orchestrate pipelines or IO.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Optional

from di_effect_core.exceptions.optional import DependencyError
from di_effect_core.optional.core import optional

# ============================================================================
# Dependency Guard
# ============================================================================

_NUMPY = optional('numpy')

# ============================================================================
# Exports
# ============================================================================

__all__ = []

# ============================================================================
# Private Helpers
# ============================================================================


def _require_numpy(module: Optional[Any]) -> Any:
    """Internal helper for require numpy."""
    if module is not None:
        return module
    try:
        return _NUMPY.require('numpy')
    except (DependencyError, RuntimeError) as exc:
        raise DependencyError('numpy is required for memmap support') from exc
