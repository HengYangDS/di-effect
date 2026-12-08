"""Cached type-hint inspection.

Responsibility: Provide cached type-hint inspection helpers so reuse stays efficient.
Usage: Use internally for typing analysis.
Boundary: No dependency resolution.
"""

# ============================================================================
# Imports
# ============================================================================

from annotationlib import Format
from annotationlib import get_annotations
from collections.abc import Callable
from functools import cache
from typing import Any

# ============================================================================
# Types and Constants
# ============================================================================

PRIMITIVE_TYPES: tuple[type, ...] = (int, str, float, bool, type(None))

# ============================================================================
# Public API
# ============================================================================


@cache
def get_type_hints_cached(target: Callable[..., Any]) -> dict[str, Any]:
    """Return cached type hints for a callable."""
    try:
        return get_annotations(target, format=Format.VALUE)
    except NameError:
        return get_annotations(target, format=Format.STRING)


# ============================================================================
# Private Helpers
# ============================================================================
