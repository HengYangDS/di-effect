"""Cached type-hint inspection.

Responsibility: Provide cached type-hint inspection helpers so reuse stays efficient.
Usage: Use internally for typing analysis.
Boundary: No dependency resolution.
"""

# ============================================================================
# Imports
# ============================================================================

from annotationlib import Format
from collections.abc import Callable
from functools import cache
from typing import Any
from typing import get_type_hints

# ============================================================================
# Types and Constants
# ============================================================================

PRIMITIVE_TYPES: tuple[type, ...] = (int, str, float, bool, type(None))

# ============================================================================
# Public API
# ============================================================================


@cache
def get_type_hints_cached(target: Callable[..., Any]) -> dict[str, Any]:
    """Return the cached type hints of a callable or a class, as `typing.get_type_hints` reads them.

    A name that cannot be resolved, such as one imported only for type checking, stays a forward
    reference; every other hint keeps its value.
    """
    try:
        return get_type_hints(target)
    except NameError:
        return get_type_hints(target, format=Format.FORWARDREF)


# ============================================================================
# Private Helpers
# ============================================================================
