"""Core constants shared across runtime and extensions."""

# ============================================================================
# Imports
# ============================================================================

from typing_extensions import Final

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'DEFAULT_ENCODING',
    'DEFAULT_MAX_COLLECTION_SIZE',
    'DEFAULT_MAX_RECURSION_DEPTH',
    'JSON_MAX_SIZE',
    'MAX_DELIMITER_LENGTH',
]

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_ENCODING: Final[str] = 'utf-8'

DEFAULT_MAX_COLLECTION_SIZE: Final[int] = 100
DEFAULT_MAX_RECURSION_DEPTH: Final[int] = 10

JSON_MAX_SIZE: Final[int] = 10_000_000
MAX_DELIMITER_LENGTH: Final[int] = 10
