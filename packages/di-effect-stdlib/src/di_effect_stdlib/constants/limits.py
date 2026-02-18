"""Limit and recursion constants for stdlib helpers.

Responsibility: Define recursion and caching defaults so behavior stays consistent.
Usage: Use when applying casting depth or cache sizing.
Boundary: No runtime logic.
"""

# ============================================================================
# Imports
# ============================================================================

from typing_extensions import Final

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'MAX_CAST_RECURSION_DEPTH',
    'DEFAULT_LRU_CACHE_SIZE',
]

# ============================================================================
# Types and Constants
# ============================================================================

MAX_CAST_RECURSION_DEPTH: Final[int] = 50
DEFAULT_LRU_CACHE_SIZE: Final[int] = 128
