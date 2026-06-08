"""Casting converter registry and primitives.

Responsibility: Define converter functions for casting so outputs stay portable.
Usage: Use within the casting pipeline.
Boundary: No config or IO policy.
"""

# ============================================================================
# Imports
# ============================================================================

import datetime
from collections.abc import Callable
from collections.abc import Iterable
from collections.abc import Sequence
from decimal import Decimal
from functools import lru_cache
from typing import Final
from typing import Protocol
from typing import cast

from di_effect_core.config.parse import parse_json_safe
from di_effect_core.config.parse import parse_list_from_str
from di_effect_core.config.parse import strip_or_none
from di_effect_core.config.parse import strip_or_raise
from di_effect_core.constants import DEFAULT_ENCODING
from di_effect_core.constants import JSON_MAX_SIZE
from di_effect_core.normalize.sequence import normalize_choice
from di_effect_core.optional.core import optional_available
from di_effect_stdlib.constants.bools import STR_TO_BOOL
from di_effect_stdlib.constants.limits import DEFAULT_LRU_CACHE_SIZE
from di_effect_stdlib.constants.strings import DECIMAL_POINT
from di_effect_stdlib.constants.strings import DEFAULT_DELIMITER
from di_effect_stdlib.dependencies import stdlib_optional_dependency
from di_effect_stdlib.registry import DEPENDENCY_DATEUTIL
from di_effect_stdlib.typeguards.collections import is_iterable_not_string
from di_effect_stdlib.typeguards.collections import is_mapping
from di_effect_stdlib.typeguards.errors import make_ambiguous_int_error
from di_effect_stdlib.typeguards.errors import make_cast_type_error
from di_effect_stdlib.typeguards.errors import make_cast_value_error
from di_effect_stdlib.typeguards.numbers import has_fractional_part
from di_effect_stdlib.typeguards.numbers import is_numeric
from di_effect_stdlib.typeguards.numbers import is_true_float
from di_effect_stdlib.typeguards.numbers import is_true_int
from di_effect_stdlib.typeguards.numbers import is_valid_bool_float
from di_effect_stdlib.typeguards.numbers import is_valid_bool_int
from di_effect_stdlib.typeguards.typing import is_none_value

# ============================================================================
# Types and Constants
# ============================================================================

_DATEUTIL = stdlib_optional_dependency(DEPENDENCY_DATEUTIL)
_Converter = Callable[..., object]
_ConverterMap = dict[type, _Converter]
_IsoParser = Callable[[str], object]
_PAIR_LEN: Final[int] = 2
_TZ_SUFFIX_LEN: Final[int] = 6
_TZ_SUFFIX_LEN_COMPACT: Final[int] = 5
_TZ_COLON_INDEX: Final[int] = 3
_TZ_DEFAULT_SUFFIX: Final[str] = '+00:00'
_ISO_PARSE_FORMATS: Final[tuple[str, ...]] = (
    '%Y-%m-%dT%H:%M:%S.%f',
    '%Y-%m-%dT%H:%M:%S',
    '%Y-%m-%d',
)

# ============================================================================
# Public API
# ============================================================================


def to_dict_value(value: object) -> dict[object, object]:
    """Convert to dict."""
    if is_none_value(value):
        return {}
    if is_mapping(value):
        return dict(value)
    if is_iterable_not_string(value):
        items = list(value)
        if not items:
            return {}
        result: dict[object, object] = {}
        for item in items:
            if not isinstance(item, (tuple, list)) or len(item) != _PAIR_LEN:
                break
            key, item_value = item
            result[key] = item_value
        else:
            return result
    if isinstance(value, str):
        v = strip_or_none(value)
        if v is None:
            return {}
        return cast('dict[object, object]', parse_json_safe(v, dict, JSON_MAX_SIZE))
    raise make_cast_type_error(value, 'dict')


def to_list_value(value: object, delim: str) -> list[object]:
    """Convert to list."""
    if isinstance(value, str):
        return parse_list_from_str(value, delim, JSON_MAX_SIZE)
    if is_iterable_not_string(value):
        return list(value)
    return [value]


def build_collection(factory: Callable[[Iterable[object]], object], items: list[object]) -> object:
    """Build collection."""
    if factory is list:
        return items
    return factory(items)


# ============================================================================
# Private Helpers
# ============================================================================


class _SupportsInt(Protocol):
    def __int__(self) -> int:
        """Return an integer representation."""
        ...


class _SupportsFloat(Protocol):
    def __float__(self) -> float:
        """Return a float representation."""
        ...


class _SupportsBytes(Protocol):
    def __bytes__(self) -> bytes:
        """Return a bytes representation."""
        ...


def _normalize_iso(value: str) -> str:
    """Normalize iso."""
    if value.endswith('Z'):
        return value[:-1] + '+00:00'
    return value


def _split_iso_tz(value: str) -> tuple[str, str | None]:
    """Split ISO value into base and timezone suffix when present."""
    if (
        len(value) >= _TZ_SUFFIX_LEN
        and value[-_TZ_SUFFIX_LEN] in '+-'
        and value[-_TZ_COLON_INDEX] == ':'
    ):
        return value[:-_TZ_SUFFIX_LEN], value[-_TZ_SUFFIX_LEN:]
    if len(value) >= _TZ_SUFFIX_LEN_COMPACT:
        suffix = value[-_TZ_SUFFIX_LEN_COMPACT:]
        if suffix[0] in '+-' and suffix[1:3].isdigit() and suffix[3:].isdigit():
            return value[:-_TZ_SUFFIX_LEN_COMPACT], suffix
    return value, None


def _normalize_tz_suffix(value: str) -> str:
    """Normalize timezone suffix to +HH:MM."""
    if len(value) == _TZ_SUFFIX_LEN_COMPACT:
        return value[:3] + ':' + value[3:]
    return value


def _strptime_tz_suffix_variants(value: str) -> tuple[str, ...]:
    """Return timezone suffix variants accepted across supported Python versions."""
    if len(value) == _TZ_SUFFIX_LEN and value[_TZ_COLON_INDEX] == ':':
        return (value, value[:_TZ_COLON_INDEX] + value[_TZ_COLON_INDEX + 1 :])
    return (value,)


def _parse_iso_with_format(base: str, tz_suffix: str, fmt: str) -> object | None:
    """Parse ISO value with a single format."""
    for suffix in _strptime_tz_suffix_variants(tz_suffix):
        value = f'{base}{suffix}'
        try:
            return datetime.datetime.strptime(value, f'{fmt}%z')
        except ValueError:
            continue
    return None


def _parse_iso_manual(value: str) -> object:
    """Parse ISO strings without fromisoformat support."""
    base, tz_suffix = _split_iso_tz(value)
    has_tz = tz_suffix is not None
    tz_suffix = _normalize_tz_suffix(tz_suffix) if tz_suffix else _TZ_DEFAULT_SUFFIX
    for fmt in _ISO_PARSE_FORMATS:
        parsed = _parse_iso_with_format(base, tz_suffix, fmt)
        if parsed is None:
            continue
        if not has_tz and isinstance(parsed, datetime.datetime) and parsed.tzinfo is not None:
            try:
                return parsed.replace(tzinfo=None)
            except TypeError:
                return parsed
        return parsed
    raise ValueError(f'Invalid isoformat: {value!r}')


def _parse_isoformat(value: str) -> datetime.date | datetime.datetime:
    """Parse one ISO date or datetime with Python 3.12 stdlib behavior."""
    if 'T' in value or ' ' in value:
        return datetime.datetime.fromisoformat(value)
    return datetime.date.fromisoformat(value)


def _stdlib_isoparse(value: str) -> object:
    """Return stdlib isoparse."""
    raw = value.strip()
    if not raw:
        raise ValueError('Invalid isoformat: empty')
    try:
        return _parse_isoformat(raw)
    except ValueError as exc:
        raise ValueError(f'Invalid isoformat: {value!r}') from exc


@lru_cache(maxsize=1)
def _get_isoparse() -> _IsoParser:
    """Return isoparse."""
    if optional_available(_DATEUTIL):
        dateutil = _DATEUTIL.require('cast._get_isoparse')
        return cast('_IsoParser', dateutil.isoparse)
    return _stdlib_isoparse


@lru_cache(maxsize=DEFAULT_LRU_CACHE_SIZE)
def _parse_bool(s: str) -> bool:
    """Parse bool."""
    try:
        normalized = normalize_choice(
            s,
            field='bool',
            allowed=STR_TO_BOOL.keys(),
            lower=True,
        )
    except ValueError as exc:
        raise ValueError(f'Invalid bool: {s!r}') from exc
    return STR_TO_BOOL[normalized]


def _to_bool(value: object) -> bool:
    """Convert to bool."""
    if isinstance(value, bool):
        return value
    if is_true_int(value):
        if is_valid_bool_int(value):
            return bool(value)
        raise ValueError(f'Invalid bool from int: {value!r}. Use 0 or 1')
    if is_true_float(value):
        if is_valid_bool_float(value):
            return bool(value)
        raise ValueError(f'Invalid bool from float: {value!r}. Use 0.0 or 1.0')
    if isinstance(value, str):
        return _parse_bool(strip_or_raise(value, 'bool'))
    raise make_cast_type_error(value, 'bool')


def _to_int(value: object) -> int:
    """Convert to int."""
    if isinstance(value, bool):
        raise make_cast_type_error(value, 'int')
    if is_true_int(value):
        return value
    if isinstance(value, str):
        v = strip_or_raise(value, 'int')
        try:
            return int(v)
        except ValueError as exc:
            if DECIMAL_POINT in v:
                f = float(v)
                if has_fractional_part(f):
                    raise make_cast_value_error(
                        v,
                        'int',
                        f'has fractional part {f - int(f)}',
                    ) from exc
                return int(f)
            raise
    return int(cast('_SupportsInt', value))


def _to_float(value: object) -> float:
    """Convert to float."""
    if isinstance(value, bool):
        raise make_cast_type_error(value, 'float')
    if is_true_float(value):
        return value
    if isinstance(value, str):
        return float(strip_or_raise(value, 'float'))
    return float(cast('_SupportsFloat', value))


def _to_decimal(value: object) -> Decimal:
    """Convert to decimal."""
    if isinstance(value, bool):
        raise make_cast_type_error(value, 'Decimal')
    if isinstance(value, Decimal):
        return value
    if is_true_float(value):
        return Decimal(str(value))
    if is_true_int(value):
        return Decimal(value)
    if isinstance(value, str):
        return Decimal(strip_or_raise(value, 'Decimal'))
    return Decimal(cast('tuple[int, Sequence[int], int]', value))


def _to_datetime(value: object, opts: dict[str, object]) -> datetime.datetime:
    """Convert to datetime."""
    if isinstance(value, datetime.datetime):
        return value
    if is_numeric(value):
        raw_tz = opts.get('tz', datetime.UTC)
        if raw_tz is not None and not isinstance(raw_tz, datetime.tzinfo):
            raise make_cast_type_error(raw_tz, 'tzinfo')
        tz = raw_tz
        return datetime.datetime.fromtimestamp(value, tz=tz)
    if isinstance(value, str):
        result = _get_isoparse()(strip_or_raise(value, 'datetime'))
        if not isinstance(result, datetime.datetime):
            raise TypeError(f'Expected datetime, got {type(result).__name__}')
        return result
    raise make_cast_type_error(value, 'datetime')


def _to_date(value: object) -> datetime.date:
    """Convert to date."""
    if isinstance(value, datetime.date) and not isinstance(value, datetime.datetime):
        return value
    if isinstance(value, datetime.datetime):
        return value.date()
    if isinstance(value, str):
        result = _get_isoparse()(strip_or_raise(value, 'date'))
        if isinstance(result, datetime.datetime):
            return result.date()
        if isinstance(result, datetime.date):
            return result
        raise TypeError(f'Expected date, got {type(result).__name__}')
    raise make_cast_type_error(value, 'date')


def _to_time(value: object) -> datetime.time:
    """Convert to time."""
    if isinstance(value, datetime.datetime):
        return value.time()
    if isinstance(value, datetime.time):
        return value
    if isinstance(value, str):
        import re

        s = strip_or_raise(value, 'time')
        match = re.match(r'^(\d{2}):(\d{2}):(\d{2})(?:\.(\d+))?$', s)
        if not match:
            raise ValueError(f'Invalid time format: {s!r}')
        h, m, sec, us = match.groups()
        us = int((us or '0').ljust(6, '0')[:6])
        return datetime.time(int(h), int(m), int(sec), us)
    raise make_cast_type_error(value, 'time')


def _to_tuple(value: object, delim: str) -> tuple[object, ...]:
    """Convert to tuple."""
    return cast('tuple[object, ...]', build_collection(tuple, to_list_value(value, delim)))


def _to_set(value: object, delim: str) -> set[object]:
    """Convert to set."""
    return cast('set[object]', build_collection(set, to_list_value(value, delim)))


def _to_frozenset(value: object, delim: str) -> frozenset[object]:
    """Convert to frozenset."""
    return cast('frozenset[object]', build_collection(frozenset, to_list_value(value, delim)))


def _to_bytes(value: object) -> bytes:
    """Convert to bytes."""
    if isinstance(value, bytes):
        return value
    if isinstance(value, bytearray):
        return bytes(value)
    if isinstance(value, str):
        return value.encode(DEFAULT_ENCODING)
    if isinstance(value, bool):
        raise make_ambiguous_int_error(int(value))
    if is_true_int(value):
        raise make_ambiguous_int_error(value)
    if hasattr(value, '__bytes__'):
        return bytes(cast('_SupportsBytes', value))
    return bytes(cast('Iterable[int]', value))


def _to_bytearray(value: object) -> bytearray:
    """Convert to bytearray."""
    if isinstance(value, bytearray):
        return value
    return bytearray(_to_bytes(value))


def _make_no_opts_converter(fn: Callable[[object], object]) -> _Converter:
    """Build no opts converter."""
    return lambda v, **_: fn(v)


def _make_delim_converter(fn: Callable[[object, str], object]) -> _Converter:
    """Build delim converter."""
    return lambda v, delim=DEFAULT_DELIMITER, **_: fn(v, delim)


def _make_opts_converter(fn: Callable[[object, dict[str, object]], object]) -> _Converter:
    """Build opts converter."""
    return lambda v, opts=None, **_: fn(v, opts or {})


# ============================================================================
# Module State
# ============================================================================

_TYPE_CONVERTERS: Final[_ConverterMap] = {
    str: lambda v, **_: str(v),
    int: _make_no_opts_converter(_to_int),
    float: _make_no_opts_converter(_to_float),
    bool: _make_no_opts_converter(_to_bool),
    Decimal: _make_no_opts_converter(_to_decimal),
    dict: _make_no_opts_converter(to_dict_value),
    list: _make_delim_converter(to_list_value),
    tuple: _make_delim_converter(_to_tuple),
    set: _make_delim_converter(_to_set),
    frozenset: _make_delim_converter(_to_frozenset),
    bytes: _make_no_opts_converter(_to_bytes),
    bytearray: _make_no_opts_converter(_to_bytearray),
    datetime.datetime: _make_opts_converter(_to_datetime),
    datetime.date: _make_no_opts_converter(_to_date),
    datetime.time: _make_no_opts_converter(_to_time),
}
