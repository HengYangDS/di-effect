"""String-related constants for stdlib utilities.

Responsibility: Define shared string delimiters and format defaults so behavior stays consistent.
Usage: Use when parsing or rendering text values.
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
    'DEFAULT_DELIMITER',
    'DECIMAL_POINT',
    'DEFAULT_STR_LINE_LENGTH',
]

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_DELIMITER: Final[str] = ','
DECIMAL_POINT: Final[str] = '.'
DEFAULT_STR_LINE_LENGTH: Final[int] = 80
