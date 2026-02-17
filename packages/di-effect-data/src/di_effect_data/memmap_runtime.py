"""Runtime dependency helpers for memmap support."""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Optional

from di_effect_core.exceptions import DependencyError
from di_effect_core.optional import optional

# ============================================================================
# Exports
# ============================================================================

__all__ = []

# ============================================================================
# Types and Constants
# ============================================================================

_NUMPY = optional('numpy')

# ============================================================================
# Private Helpers
# ============================================================================


def _require_numpy(module: Optional[Any]) -> Any:
    if module is not None:
        return module
    try:
        return _NUMPY.require('numpy')
    except (DependencyError, RuntimeError) as exc:
        raise DependencyError('numpy is required for memmap support') from exc
