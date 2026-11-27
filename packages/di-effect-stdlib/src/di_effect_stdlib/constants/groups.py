"""Type grouping constants for stdlib utilities.

Responsibility: Define shared type groups and type metadata so typing stays consistent.
Usage: Use to avoid duplicating shared type groups and sizing metadata.
Boundary: No runtime logic.
"""

# ============================================================================
# Imports
# ============================================================================

import datetime as dt
import decimal
import pathlib
import uuid
from typing import Final

# ============================================================================
# Types and Constants
# ============================================================================

PRIMITIVES: Final[tuple] = (str, int, float, bool, type(None))
TEMPORAL_TYPES: Final[tuple] = (dt.datetime, dt.date, dt.time)
STR_CONVERTIBLE_TYPES: Final[tuple] = (
    dt.timedelta,
    pathlib.Path,
    pathlib.PurePath,
    uuid.UUID,
    decimal.Decimal,
)
COLLECTION_TYPES: Final[tuple] = (list, tuple, set, frozenset)
SEQUENCE_TYPES: Final[tuple] = (list, tuple)
DICT_TYPE_ARGS: Final[int] = 2
