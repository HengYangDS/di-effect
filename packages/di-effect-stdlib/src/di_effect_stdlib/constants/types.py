"""Type-centric constants for stdlib utilities.

Responsibility: Define shared type groupings and type metadata so typing stays consistent.
Usage: Use to avoid duplicating type tuples and type sizing.
Boundary: No runtime logic.
"""

# ============================================================================
# Imports
# ============================================================================

import datetime
import decimal
import pathlib
import uuid

from typing_extensions import Final

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'PRIMITIVES',
    'TEMPORAL_TYPES',
    'STR_CONVERTIBLE_TYPES',
    'COLLECTION_TYPES',
    'SEQUENCE_TYPES',
    'DICT_TYPE_ARGS',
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

COLLECTION_TYPES: Final[tuple] = (list, tuple, set, frozenset)
SEQUENCE_TYPES: Final[tuple] = (list, tuple)

DICT_TYPE_ARGS: Final[int] = 2
