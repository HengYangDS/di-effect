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
from typing import get_type_hints

from di_effect_compat.runtime.cache import cache

# ============================================================================
# Types and Constants
# ============================================================================

PRIMITIVE_TYPES: Tuple[type, ...] = (int, str, float, bool, type(None))

# ============================================================================
# Public API
# ============================================================================


@cache
def get_type_hints_cached(target: Callable[..., Any]) -> Dict[str, Any]:
    """Return cached type hints for a callable."""
    try:
        return get_type_hints(target)
    except NameError:
        return _raw_annotations(target)


# ============================================================================
# Private Helpers
# ============================================================================


def _raw_annotations(target: Callable[..., Any]) -> Dict[str, Any]:
    """Return annotations without evaluating local forward references."""
    return dict(getattr(target, '__annotations__', {}) or {})
