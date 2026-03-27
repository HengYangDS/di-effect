"""Cached type-hint inspection.

Responsibility: Provide cached type-hint inspection helpers so reuse stays efficient.
Usage: Use internally for typing analysis.
Boundary: No dependency resolution.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Callable
from typing import Dict
from typing import Tuple
from typing import get_type_hints as _get_type_hints

from di_effect_compat.cache import cache

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'get_type_hints_cached',
    'PRIMITIVE_TYPES',
]

# ============================================================================
# Types and Constants
# ============================================================================

PRIMITIVE_TYPES: Tuple[type, ...] = (int, str, float, bool, type(None))

# ============================================================================
# Public API
# ============================================================================


@cache
def get_type_hints_cached(target: Callable[..., Any]) -> Dict[str, Any]:
    """Return cached type hints for a callable.

    Args:
        target (Callable[..., Any]): Callable to inspect for annotations.

    Returns:
        Dict[str, Any]: Cached type-hint mapping for the target.
    """
    return _get_type_hints(target)
