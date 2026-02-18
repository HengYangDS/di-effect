"""Stdlib constants shared across helpers.

Responsibility: Define shared constants and defaults.
Usage: Import constants instead of duplicating literals.
Boundary: No runtime logic.
"""

# ============================================================================
# Imports
# ============================================================================

import datetime
import decimal
import pathlib
import uuid
from typing import Dict

from typing_extensions import Final

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'COLLECTION_TYPES',
    'DECIMAL_POINT',
    'DEFAULT_DELIMITER',
    'DEFAULT_LRU_CACHE_SIZE',
    'DEFAULT_STR_LINE_LENGTH',
    'DICT_TYPE_ARGS',
    'MAX_CAST_RECURSION_DEPTH',
    'PRIMITIVES',
    'SEQUENCE_TYPES',
    'STR_CONVERTIBLE_TYPES',
    'STR_TO_BOOL',
    'TEMPORAL_TYPES',
    'VALID_BOOL_FLOATS',
    'VALID_BOOL_INTS',
]

# ============================================================================
# Types and Constants
# ============================================================================

PRIMITIVES: Final[tuple] = (str, int, float, bool, type(None))

TEMPORAL_TYPES: Final[tuple] = (datetime.datetime, datetime.date, datetime.time)

STR_CONVERTIBLE_TYPES: Final[tuple] = (
    datetime.timedelta,
    pathlib.Path,
    pathlib.PurePath,
    uuid.UUID,
    decimal.Decimal,
)

STR_TO_BOOL: Final[Dict[str, bool]] = {
    '1': True,
    'true': True,
    'yes': True,
    'on': True,
    'y': True,
    't': True,
    '0': False,
    'false': False,
    'no': False,
    'off': False,
    'n': False,
    'f': False,
}

VALID_BOOL_INTS: Final[frozenset] = frozenset({0, 1})
VALID_BOOL_FLOATS: Final[frozenset] = frozenset({0.0, 1.0})

DICT_TYPE_ARGS: Final[int] = 2
COLLECTION_TYPES: Final[tuple] = (list, tuple, set, frozenset)
SEQUENCE_TYPES: Final[tuple] = (list, tuple)

DEFAULT_DELIMITER: Final[str] = ','
DECIMAL_POINT: Final[str] = '.'

MAX_CAST_RECURSION_DEPTH: Final[int] = 50
DEFAULT_LRU_CACHE_SIZE: Final[int] = 128
DEFAULT_STR_LINE_LENGTH: Final[int] = 80
