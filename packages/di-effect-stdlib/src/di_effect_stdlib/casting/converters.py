"""Casting converter registry and primitives.

Responsibility: Define converter functions for casting so outputs stay portable.
Usage: Use within the casting pipeline.
Boundary: No config or IO policy.
"""

# ============================================================================
# Imports
# ============================================================================

import datetime
from decimal import Decimal
from functools import lru_cache
from typing import Any
from typing import Callable
from typing import Dict
from typing import FrozenSet
from typing import Iterable
from typing import List
from typing import Optional
from typing import Set
from typing import Tuple
from typing import cast

from typing_extensions import Final

from di_effect_compat.datetime import date_fromisoformat
from di_effect_compat.datetime import parse_isoformat
from di_effect_core.config.parsing import parse_json_safe
from di_effect_core.config.parsing import parse_list_from_str
from di_effect_core.config.parsing import strip_or_none
from di_effect_core.config.parsing import strip_or_raise
from di_effect_core.constants import DEFAULT_ENCODING
from di_effect_core.constants import JSON_MAX_SIZE
from di_effect_core.normalize.sequence import normalize_choice
from di_effect_core.optional.core import optional
from di_effect_core.optional.core import optional_available
from di_effect_stdlib.constants.bools import STR_TO_BOOL
from di_effect_stdlib.constants.limits import DEFAULT_LRU_CACHE_SIZE
from di_effect_stdlib.constants.strings import DECIMAL_POINT
from di_effect_stdlib.constants.strings import DEFAULT_DELIMITER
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
# Dependency Guard
# ============================================================================

_DATEUTIL = optional('python-dateutil', import_path='dateutil.parser')

# ============================================================================
# Exports
# ============================================================================

__all__ = []

# ============================================================================
# Types and Constants
# ============================================================================

Converter = Callable[..., Any]
ConverterMap = Dict[type, Converter]
IsoParser = Callable[[str], Any]

PAIR_LEN: Final[int] = 2
TZ_SUFFIX_LEN: Final[int] = 6
TZ_SUFFIX_LEN_COMPACT: Final[int] = 5
TZ_COLON_INDEX: Final[int] = 3
TZ_DEFAULT_SUFFIX: Final[str] = '+00:00'
ISO_PARSE_FORMATS: Final[Tuple[str, ...]] = (
    '%Y-%m-%dT%H:%M:%S.%f',
    '%Y-%m-%dT%H:%M:%S',
    '%Y-%m-%d',
)

# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_iso(value: str) -> str:
    """Normalize iso.

    Args:
        value (str): Value value.

    Returns:
        str: Return value.
    """
    if value.endswith('Z'):
        return value[:-1] + '+00:00'
    return value


def _split_iso_tz(value: str) -> Tuple[str, Optional[str]]:
    """Split ISO value into base and timezone suffix when present.

    Args:
        value (str): Value value.

    Returns:
        Tuple[str, Optional[str]]: Return value.
    """
    if (
        len(value) >= TZ_SUFFIX_LEN
        and value[-TZ_SUFFIX_LEN] in '+-'
        and value[-TZ_COLON_INDEX] == ':'
    ):
        return value[:-TZ_SUFFIX_LEN], value[-TZ_SUFFIX_LEN:]
    if len(value) >= TZ_SUFFIX_LEN_COMPACT:
        suffix = value[-TZ_SUFFIX_LEN_COMPACT:]
        if suffix[0] in '+-' and suffix[1:3].isdigit() and suffix[3:].isdigit():
            return value[:-TZ_SUFFIX_LEN_COMPACT], suffix
    return value, None


def _normalize_tz_suffix(value: str) -> str:
    """Normalize timezone suffix to +HH:MM.

    Args:
        value (str): Value value.

    Returns:
        str: Return value.
    """
    if len(value) == TZ_SUFFIX_LEN_COMPACT:
        return value[:3] + ':' + value[3:]
    return value


def _compact_tz_suffix(value: str) -> str:
    """Return timezone suffix in ``+HHMM`` form for ``strptime``.

    Args:
        value (str): Timezone suffix value.

    Returns:
        str: Compact timezone suffix.
    """
    if len(value) == TZ_SUFFIX_LEN and value[TZ_COLON_INDEX] == ':':
        return value[:TZ_COLON_INDEX] + value[TZ_COLON_INDEX + 1 :]
    return value


def _parse_iso_with_format(base: str, tz_suffix: str, fmt: str) -> Optional[Any]:
    """Parse ISO value with a single format.

    Args:
        base (str): Base value.
        tz_suffix (str): Tz suffix value.
        fmt (str): Fmt value.

    Returns:
        Optional[Any]: Return value.
    """
    if fmt == '%Y-%m-%d':
        try:
            return date_fromisoformat(base)
        except ValueError:
            return None
    value = f'{base}{_compact_tz_suffix(tz_suffix)}'
    try:
        parsed = datetime.datetime.strptime(value, f'{fmt}%z')
    except ValueError:
        return None
    return parsed


def _parse_iso_manual(value: str) -> Any:
    """Parse ISO strings without fromisoformat support.

    Args:
        value (str): Value value.

    Returns:
        Any: Return value.

    Raises:
        ValueError: Raised when the operation fails.
    """
    base, tz_suffix = _split_iso_tz(value)
    has_tz = tz_suffix is not None
    tz_suffix = _normalize_tz_suffix(tz_suffix) if tz_suffix else TZ_DEFAULT_SUFFIX
    for fmt in ISO_PARSE_FORMATS:
        parsed = _parse_iso_with_format(base, tz_suffix, fmt)
        if parsed is None:
            continue
        if not has_tz and getattr(parsed, 'tzinfo', None) is not None:
            try:
                return parsed.replace(tzinfo=None)
            except TypeError:
                return parsed
        return parsed
    raise ValueError(f'Invalid isoformat: {value!r}')


def _stdlib_isoparse(value: str) -> Any:
    """Return stdlib isoparse.

    Args:
        value (str): Value value.

    Returns:
        Any: Return value.

    Raises:
        ValueError: Raised when the operation fails.
    """
    raw = value.strip()
    if not raw:
        raise ValueError('Invalid isoformat: empty')
    try:
        return parse_isoformat(raw)
    except ValueError as exc:
        raise ValueError(f'Invalid isoformat: {value!r}') from exc


@lru_cache(maxsize=1)
def _get_isoparse() -> IsoParser:
    """Return isoparse.

    Returns:
        IsoParser: Return value.
    """
    if optional_available(_DATEUTIL):
        dateutil = _DATEUTIL.require('cast._get_isoparse')
        return cast(IsoParser, dateutil.isoparse)
    return _stdlib_isoparse


@lru_cache(maxsize=DEFAULT_LRU_CACHE_SIZE)
def _parse_bool(s: str) -> bool:
    """Parse bool.

    Args:
        s (str): S value.

    Returns:
        bool: Return value.

    Raises:
        ValueError: Raised when the operation fails.
    """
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


def _to_bool(value: Any) -> bool:
    """Convert to bool.

    Args:
        value (Any): Value value.

    Returns:
        bool: Return value.

    Raises:
        ValueError: Raised when the operation fails.
        make_cast_type_error: Raised when the operation fails.
    """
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


def _to_int(value: Any) -> int:
    """Convert to int.

    Args:
        value (Any): Value value.

    Returns:
        int: Return value.

    Raises:
        make_cast_type_error: Raised when the operation fails.
        make_cast_value_error: Raised when the operation fails.
        ValueError: Raised when the operation fails.
    """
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
    return int(value)


def _to_float(value: Any) -> float:
    """Convert to float.

    Args:
        value (Any): Value value.

    Returns:
        float: Return value.

    Raises:
        make_cast_type_error: Raised when the operation fails.
    """
    if isinstance(value, bool):
        raise make_cast_type_error(value, 'float')
    if is_true_float(value):
        return value
    if isinstance(value, str):
        return float(strip_or_raise(value, 'float'))
    return float(value)


def _to_decimal(value: Any) -> Decimal:
    """Convert to decimal.

    Args:
        value (Any): Value value.

    Returns:
        Decimal: Return value.

    Raises:
        make_cast_type_error: Raised when the operation fails.
    """
    if isinstance(value, bool):
        raise make_cast_type_error(value, 'Decimal')
    if isinstance(value, Decimal):
        return value
    if is_true_float(value):
        return Decimal(str(value))
    if isinstance(value, str):
        return Decimal(strip_or_raise(value, 'Decimal'))
    return Decimal(value)


def _to_datetime(value: Any, opts: Dict[str, Any]) -> datetime.datetime:
    """Convert to datetime.

    Args:
        value (Any): Value value.
        opts (Dict[str, Any]): Opts value.

    Returns:
        datetime.datetime: Return value.

    Raises:
        TypeError: Raised when the operation fails.
        make_cast_type_error: Raised when the operation fails.
    """
    if isinstance(value, datetime.datetime):
        return value
    if is_numeric(value):
        tz = opts.get('tz', datetime.timezone.utc)
        return datetime.datetime.fromtimestamp(value, tz=tz)
    if isinstance(value, str):
        result = _get_isoparse()(strip_or_raise(value, 'datetime'))
        if not isinstance(result, datetime.datetime):
            raise TypeError(f'Expected datetime, got {type(result).__name__}')
        return result
    raise make_cast_type_error(value, 'datetime')


def _to_date(value: Any) -> datetime.date:
    """Convert to date.

    Args:
        value (Any): Value value.

    Returns:
        datetime.date: Parsed date value.

    Raises:
        TypeError: When the value cannot be converted to a date.
        make_cast_type_error: When the value type is not supported.
    """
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


def _to_time(value: Any) -> datetime.time:
    """Convert to time.

    Args:
        value (Any): Value value.

    Returns:
        datetime.time: Return value.

    Raises:
        ValueError: Raised when the operation fails.
        make_cast_type_error: Raised when the operation fails.
    """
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


def _to_dict(value: Any) -> Dict[str, Any]:
    """Convert to dict.

    Args:
        value (Any): Value value.

    Returns:
        Dict[str, Any]: Return value.

    Raises:
        make_cast_type_error: Raised when the operation fails.
    """
    if is_none_value(value):
        return {}
    if is_mapping(value):
        return dict(value)
    if is_iterable_not_string(value):
        items = list(value)
        if not items:
            return {}
        if all(isinstance(item, (tuple, list)) and len(item) == PAIR_LEN for item in items):
            return dict(items)
    if isinstance(value, str):
        v = strip_or_none(value)
        if v is None:
            return {}
        return cast(Dict[str, Any], parse_json_safe(v, dict, JSON_MAX_SIZE))
    raise make_cast_type_error(value, 'dict')


def _to_list(value: Any, delim: str) -> List[Any]:
    """Convert to list.

    Args:
        value (Any): Value value.
        delim (str): Delim value.

    Returns:
        List[Any]: Return value.
    """
    if isinstance(value, str):
        return parse_list_from_str(value, delim, JSON_MAX_SIZE)
    if is_iterable_not_string(value):
        return list(value)
    return [value]


def _build_collection(factory: Callable[[Iterable[Any]], Any], items: List[Any]) -> Any:
    """Build collection.

    Args:
        factory (Callable[[Iterable[Any]], Any]): Factory value.
        items (List[Any]): Items value.

    Returns:
        Any: Return value.
    """
    if factory is list:
        return items
    return factory(items)


def _to_tuple(value: Any, delim: str) -> Tuple[Any, ...]:
    """Convert to tuple.

    Args:
        value (Any): Value value.
        delim (str): Delim value.

    Returns:
        Tuple[Any, ...]: Return value.
    """
    return cast(Tuple[Any, ...], _build_collection(tuple, _to_list(value, delim)))


def _to_set(value: Any, delim: str) -> Set[Any]:
    """Convert to set.

    Args:
        value (Any): Value value.
        delim (str): Delim value.

    Returns:
        Set[Any]: Return value.
    """
    return cast(Set[Any], _build_collection(set, _to_list(value, delim)))


def _to_frozenset(value: Any, delim: str) -> FrozenSet[Any]:
    """Convert to frozenset.

    Args:
        value (Any): Value value.
        delim (str): Delim value.

    Returns:
        FrozenSet[Any]: Return value.
    """
    return cast(FrozenSet[Any], _build_collection(frozenset, _to_list(value, delim)))


def _to_bytes(value: Any) -> bytes:
    """Convert to bytes.

    Args:
        value (Any): Value value.

    Returns:
        bytes: Return value.

    Raises:
        make_ambiguous_int_error: Raised when the operation fails.
    """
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
    return bytes(value)


def _to_bytearray(value: Any) -> bytearray:
    """Convert to bytearray.

    Args:
        value (Any): Value value.

    Returns:
        bytearray: Return value.
    """
    if isinstance(value, bytearray):
        return value
    return bytearray(_to_bytes(value))


def _make_no_opts_converter(fn: Callable[[Any], Any]) -> Converter:
    """Build no opts converter.

    Args:
        fn (Callable[[Any], Any]): Fn value.

    Returns:
        Converter: Return value.
    """
    return lambda v, **_: fn(v)


def _make_delim_converter(fn: Callable[[Any, str], Any]) -> Converter:
    """Build delim converter.

    Args:
        fn (Callable[[Any, str], Any]): Fn value.

    Returns:
        Converter: Return value.
    """
    return lambda v, delim=DEFAULT_DELIMITER, **_: fn(v, delim)


def _make_opts_converter(fn: Callable[[Any, Dict[str, Any]], Any]) -> Converter:
    """Build opts converter.

    Args:
        fn (Callable[[Any, Dict[str, Any]], Any]): Fn value.

    Returns:
        Converter: Return value.
    """
    return lambda v, opts=None, **_: fn(v, opts or {})


# ============================================================================
# Module State
# ============================================================================

_TYPE_CONVERTERS: Final[ConverterMap] = {
    str: lambda v, **_: str(v),
    int: _make_no_opts_converter(_to_int),
    float: _make_no_opts_converter(_to_float),
    bool: _make_no_opts_converter(_to_bool),
    Decimal: _make_no_opts_converter(_to_decimal),
    dict: _make_no_opts_converter(_to_dict),
    list: _make_delim_converter(_to_list),
    tuple: _make_delim_converter(_to_tuple),
    set: _make_delim_converter(_to_set),
    frozenset: _make_delim_converter(_to_frozenset),
    bytes: _make_no_opts_converter(_to_bytes),
    bytearray: _make_no_opts_converter(_to_bytearray),
    datetime.datetime: _make_opts_converter(_to_datetime),
    datetime.date: _make_no_opts_converter(_to_date),
    datetime.time: _make_no_opts_converter(_to_time),
}
