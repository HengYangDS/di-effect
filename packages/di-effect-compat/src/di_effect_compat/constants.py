"""Shared constants for type checking, limits, and conversions."""

import datetime
import decimal
import pathlib
import uuid
from typing import Dict

from typing_extensions import Final

__all__ = [
    'COLLECTION_TYPES',
    'DECIMAL_POINT',
    'DEFAULT_DELIMITER',
    'DEFAULT_ENCODING',
    'DEFAULT_LRU_CACHE_SIZE',
    'DEFAULT_MAX_COLLECTION_SIZE',
    'DEFAULT_MAX_RECURSION_DEPTH',
    'DEFAULT_STR_LINE_LENGTH',
    'DICT_TYPE_ARGS',
    'JSON_MAX_SIZE',
    'MAX_CAST_RECURSION_DEPTH',
    'MAX_DELIMITER_LENGTH',
    'PRIMITIVES',
    'SEQUENCE_TYPES',
    'STR_CONVERTIBLE_TYPES',
    'STR_TO_BOOL',
    'TEMPORAL_TYPES',
    'VALID_BOOL_FLOATS',
    'VALID_BOOL_INTS',
]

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
DEFAULT_ENCODING: Final[str] = 'utf-8'
DECIMAL_POINT: Final[str] = '.'

MAX_DELIMITER_LENGTH: Final[int] = 10
MAX_CAST_RECURSION_DEPTH: Final[int] = 50

DEFAULT_MAX_COLLECTION_SIZE: Final[int] = 100
DEFAULT_MAX_RECURSION_DEPTH: Final[int] = 10
JSON_MAX_SIZE: Final[int] = 10_000_000

DEFAULT_LRU_CACHE_SIZE: Final[int] = 128
DEFAULT_STR_LINE_LENGTH: Final[int] = 80

