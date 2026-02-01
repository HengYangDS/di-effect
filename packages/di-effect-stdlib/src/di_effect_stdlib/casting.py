"""Zero-overhead type casting with intelligent conversion strategies.

Supports primitives, collections, temporal types, generics, and Union types
using direct type identity checks and categorized dispatchers.

Architecture:
    Fast paths (type identity, Optional) → Union/Generic handlers →
    Type dispatchers (4 categories) → Fallback (constructor)

Examples:
    >>> cast('123', int)
    123
    >>> cast('1,2,3', List[int])
    [1, 2, 3]
    >>> cast(None, Union[int, None])
    None

Custom Strategies (Auto-Registration):
    >>> from di_effect_stdlib.casting import CastStrategyBase
    >>> import uuid
    >>>
    >>> class UUIDCastStrategy(CastStrategyBase):
    ...     '''Automatically registered on class definition'''
    ...     def can_cast(self, value, target):
    ...         return target is uuid.UUID and isinstance(value, str)
    ...
    ...     def cast(self, value, target):
    ...         return uuid.UUID(value)
    ...
    >>> # Automatically registered - works immediately!
    >>> result = cast('550e8400-e29b-41d4-a716-446655440000', uuid.UUID)
    >>> assert isinstance(result, uuid.UUID)

Manual Registration (Alternative):
    >>> register_cast_strategy(MyStrategy())

Notes:
    - Union order matters: Union[str, int]("123") → "123", Union[int, str]("123") → 123
    - Heterogeneous tuples unsupported: use Tuple[T, ...] not Tuple[int, str]
    - Strict validation: "123.9" → int raises ValueError (has fractional part)

"""

# ============================================================================
# Imports
# ============================================================================

import datetime
from decimal import Decimal
from functools import lru_cache
from typing import TYPE_CHECKING
from typing import Any
from typing import Callable
from typing import Dict
from typing import FrozenSet
from typing import Iterable
from typing import List
from typing import Optional
from typing import Set
from typing import Tuple
from typing import Type
from typing import TypeVar
from typing import Union
from typing import cast as typing_cast
from typing import overload

from typing_extensions import Final

from di_effect_compat.patches import frozen
from di_effect_compat.constants import DECIMAL_POINT
from di_effect_compat.constants import DEFAULT_DELIMITER
from di_effect_compat.constants import DEFAULT_ENCODING
from di_effect_compat.constants import DEFAULT_LRU_CACHE_SIZE
from di_effect_compat.constants import DICT_TYPE_ARGS
from di_effect_compat.constants import JSON_MAX_SIZE
from di_effect_compat.constants import MAX_CAST_RECURSION_DEPTH
from di_effect_compat.constants import MAX_DELIMITER_LENGTH
from di_effect_compat.constants import STR_TO_BOOL
from di_effect_core.optional import optional
from di_effect_core.optional import optional_available
from di_effect_core.result.core import Result
from di_effect_core.result.safe import attempt
from di_effect_core.strategies import StrategyRegistry
from di_effect_core.normalize import normalize_choice
from di_effect_stdlib.typeguards import filter_none_types
from di_effect_stdlib.typeguards import has_fractional_part
from di_effect_stdlib.typeguards import has_type_args
from di_effect_stdlib.typeguards import is_iterable_not_string
from di_effect_stdlib.typeguards import is_mapping
from di_effect_stdlib.typeguards import is_none_value
from di_effect_stdlib.typeguards import is_numeric
from di_effect_stdlib.typeguards import is_true_float
from di_effect_stdlib.typeguards import is_true_int
from di_effect_stdlib.typeguards import is_valid_bool_float
from di_effect_stdlib.typeguards import is_valid_bool_int
from di_effect_stdlib.typeguards import make_ambiguous_int_error
from di_effect_stdlib.typeguards import make_cast_type_error
from di_effect_stdlib.typeguards import make_cast_value_error
from di_effect_stdlib.typeguards import make_union_cast_error
from di_effect_stdlib.typeguards import parse_json_safe
from di_effect_stdlib.typeguards import parse_list_from_str
from di_effect_stdlib.typeguards import strip_or_none
from di_effect_stdlib.typeguards import strip_or_raise

# ============================================================================
# Public API
# ============================================================================

__all__ = [
    'cast',
    'cast_result',
    'CastStrategyBase',
    'register_cast_strategy',
    'list_cast_strategies',
    'reset_cast_strategies',
    'try_cast',
]

# ============================================================================
# Type Variables & Aliases
# ============================================================================

T = TypeVar('T')

if TYPE_CHECKING:
    _CastTarget = Type[T]  # Strict at dev time
else:
    _CastTarget = Any  # Flexible at runtime

# ============================================================================
# Typing Alias Normalization
# ============================================================================

_TYPING_ALIAS_MAP: Final[Dict[Any, type]] = {
    Dict: dict,
    List: list,
    Tuple: tuple,
    Set: set,
    FrozenSet: frozenset,
}


def _canonical_target(target: Type[Any]) -> Type[Any]:
    return typing_cast(Type[Any], _TYPING_ALIAS_MAP.get(target, target))


def _canonical_origin(origin: Any) -> Any:
    return _TYPING_ALIAS_MAP.get(origin, origin)

# ============================================================================
# Cast Context (Strategy Kernel)
# ============================================================================


@frozen
class CastContext:
    """Precomputed context for strategy dispatch."""

    value: Any
    target: Type[Any]
    origin: Any
    args: Tuple[type, ...]
    delim: str
    depth: int
    opts: Dict[str, Any]

# ============================================================================
# Custom Cast Strategy Registry (Extensibility via Open/Closed Principle)
# ============================================================================

_custom_strategy_registry: StrategyRegistry[Any] = StrategyRegistry()
_DATEUTIL = optional('python-dateutil', import_path='dateutil.parser')


def _normalize_iso(value: str) -> str:
    if value.endswith('Z'):
        return value[:-1] + '+00:00'
    return value


def _stdlib_isoparse(value: str) -> Any:
    raw = value.strip()
    if not raw:
        raise ValueError('Invalid isoformat: empty')

    normalized = _normalize_iso(raw)

    if hasattr(datetime.datetime, 'fromisoformat'):
        try:
            return datetime.datetime.fromisoformat(normalized)
        except ValueError:
            try:
                return datetime.date.fromisoformat(normalized)
            except ValueError as exc:
                raise ValueError(f'Invalid isoformat: {value!r}') from exc

    tzinfo = None
    if normalized.endswith('+00:00'):
        tzinfo = datetime.timezone.utc
        normalized = normalized[:-6]

    for fmt in ('%Y-%m-%dT%H:%M:%S.%f', '%Y-%m-%dT%H:%M:%S', '%Y-%m-%d'):
        try:
            parsed = datetime.datetime.strptime(normalized, fmt)  # noqa: DTZ007
            if tzinfo is not None:
                parsed = parsed.replace(tzinfo=tzinfo)
            return parsed
        except ValueError:
            continue

    raise ValueError(f'Invalid isoformat: {value!r}')


@lru_cache(maxsize=1)
def _get_isoparse() -> Callable[[str], Any]:
    if optional_available(_DATEUTIL):
        dateutil = _DATEUTIL.require('cast._get_isoparse')
        return dateutil.isoparse
    return _stdlib_isoparse

class CastStrategyBase:
    """Base class for cast strategies with auto-registration.

    Subclasses are automatically registered unless register=False is specified.
    This eliminates boilerplate and follows the pattern used by Django models
    and Flask blueprints.

    Examples:
        >>> import uuid
        >>> from di_effect_stdlib.casting import CastStrategyBase, cast
        >>>
        >>> # Auto-registration on class definition
        >>> class UUIDCastStrategy(CastStrategyBase):
        ...     def can_cast(self, value, target):
        ...         return target is uuid.UUID and isinstance(value, str)
        ...
        ...     def cast(self, value, target):
        ...         return uuid.UUID(value)
        ...
        >>> # No manual registration needed - works immediately!
        >>> result = cast('550e8400-e29b-41d4-a716-446655440000', uuid.UUID)
        >>> assert isinstance(result, uuid.UUID)

        >>> # Opt-out of auto-registration for abstract base classes
        >>> class AbstractStrategy(CastStrategyBase, register=False):
        ...     '''Not registered - use as base for concrete strategies'''
        ...     def can_cast(self, value, target):
        ...         raise NotImplementedError
        ...
        ...     def cast(self, value, target):
        ...         raise NotImplementedError

    """

    __slots__ = ()

    def __init_subclass__(
        cls,
        register: bool = True,
        priority: int = 0,
        **kwargs: Any
    ) -> None:
        """Auto-register subclasses as cast strategies (PEP 487).

        Args:
            register: If True (default), automatically register this strategy.
                     Set to False for abstract base classes.
            **kwargs: Additional keyword arguments for super().__init_subclass__.

        """
        super().__init_subclass__(**kwargs)
        if register:
            # Instantiate and register the strategy
            register_cast_strategy(cls(), priority=priority)

    def can_cast(self, value: Any, target: type) -> bool:
        """Check if this strategy can convert value to target type.

        Args:
            value: The value to potentially cast.
            target: The target type to cast to.

        Returns:
            True if this strategy can handle the conversion, False otherwise.

        """
        raise NotImplementedError(
            f'{type(self).__name__} must implement can_cast()'
        )

    def cast(self, value: Any, target: type) -> Any:
        """Convert value to target type.

        Args:
            value: The value to cast.
            target: The target type to cast to.

        Returns:
            The converted value.

        Raises:
            ValueError: If conversion fails.
            TypeError: If types are incompatible.

        """
        raise NotImplementedError(
            f'{type(self).__name__} must implement cast()'
        )


def register_cast_strategy(strategy: Any, *, priority: int = 0) -> None:
    """Register a custom cast strategy (Open/Closed Principle).

    Allows extending cast() with custom type conversions without modifying
    core code. Strategies are tried by priority, then reverse registration order.

    Args:
        strategy: Object implementing CastStrategy protocol:
            - can_cast(value: Any, target: type) -> bool
            - cast(value: Any, target: type) -> Any

    Example:
        >>> import uuid
        >>> from di_effect_stdlib.casting import cast, register_cast_strategy
        >>>
        >>> class UUIDCastStrategy:
        ...     def can_cast(self, value, target):
        ...         return target is uuid.UUID and isinstance(value, str)
        ...     def cast(self, value, target):
        ...         return uuid.UUID(value)
        >>>
        >>> register_cast_strategy(UUIDCastStrategy())
        >>> result = cast('550e8400-e29b-41d4-a716-446655440000', uuid.UUID)
        >>> isinstance(result, uuid.UUID)
        True

    Related: implement can_cast/cast or subclass CastStrategyBase.
    """
    _custom_strategy_registry.register(strategy, priority=priority)


def list_cast_strategies() -> List[Any]:
    """Return registered strategies in execution order (priority + LIFO)."""
    return _custom_strategy_registry.snapshot()


def reset_cast_strategies(strategies: Iterable[Any] = ()) -> None:
    """Reset registry to the provided strategies (order preserved)."""
    _custom_strategy_registry.reset(strategies)


def cast_result(
    value: Any,
    target: Type[T],
    *,
    delimiter: str = DEFAULT_DELIMITER,
    _depth: int = 0,
    **options: Any
) -> Result[Exception, T]:
    """Cast and capture exceptions as Result."""
    return attempt(
        cast,
        value,
        target,
        delim=delimiter,
        _depth=_depth,
        **options,
    )


def try_cast(
    value: Any,
    target: Type[T],
    *,
    delimiter: str = DEFAULT_DELIMITER,
    default: Any = None,
    _depth: int = 0,
    **options: Any
) -> Any:
    """Cast value and return default when conversion fails."""
    result = cast_result(
        value,
        target,
        delimiter=delimiter,
        _depth=_depth,
        **options,
    )
    if result.is_success():
        return result.value
    return default

# ============================================================================
# Boolean Converters
# ============================================================================

@lru_cache(maxsize=DEFAULT_LRU_CACHE_SIZE)
def _parse_bool(s: str) -> bool:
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

# ============================================================================
# Numeric Converters
# ============================================================================

def _to_int(value: Any) -> int:
    if is_true_int(value):
        return value
    if isinstance(value, str):
        v = strip_or_raise(value, 'int')
        # EAFP: Try direct int() first (common case), fallback to float for decimals
        try:
            return int(v)
        except ValueError as exc:
            # Might be a decimal string like "123.0"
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
    if is_true_float(value):
        return value
    if isinstance(value, str):
        return float(strip_or_raise(value, 'float'))
    return float(value)

def _to_decimal(value: Any) -> Decimal:
    if isinstance(value, Decimal):
        return value
    if is_true_float(value):
        return Decimal(str(value))
    if isinstance(value, str):
        return Decimal(strip_or_raise(value, 'Decimal'))
    return Decimal(value)

# ============================================================================
# Temporal Converters (datetime extracts .date()/.time(), supports timestamps/ISO 8601)
# ============================================================================

def _to_datetime(value: Any, opts: Dict[str, Any]) -> datetime.datetime:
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
    if isinstance(value, datetime.date) and not isinstance(value, datetime.datetime):
        return value
    if isinstance(value, datetime.datetime):
        return value.date()
    if isinstance(value, str):
        result = _get_isoparse()(strip_or_raise(value, 'date'))
        if isinstance(result, datetime.datetime):
            return result.date()
        return result
    raise make_cast_type_error(value, 'date')

def _to_time(value: Any) -> datetime.time:
    if isinstance(value, datetime.datetime):
        return value.time()
    if isinstance(value, datetime.time):
        return value
    if isinstance(value, str):
        # Simple time parsing: HH:MM:SS[.ffffff]
        import re
        s = strip_or_raise(value, 'time')
        match = re.match(r'^(\d{2}):(\d{2}):(\d{2})(?:\.(\d+))?$', s)
        if not match:
            raise ValueError(f'Invalid time format: {s!r}')
        h, m, sec, us = match.groups()
        us = int((us or '0').ljust(6, '0')[:6])  # Pad/truncate to 6 digits
        return datetime.time(int(h), int(m), int(sec), us)
    raise make_cast_type_error(value, 'time')

# ============================================================================
# Collection Converters
# ============================================================================

def _to_dict(value: Any) -> Dict[str, Any]:
    if is_none_value(value):
        return {}
    if is_mapping(value):
        return dict(value)
    if is_iterable_not_string(value):
        items = list(value)
        if not items:
            return {}
        if all(isinstance(item, (tuple, list)) and len(item) == 2 for item in items):
            return dict(items)
    if isinstance(value, str):
        v = strip_or_none(value)
        if v is None:
            return {}
        return parse_json_safe(v, dict, JSON_MAX_SIZE)
    raise make_cast_type_error(value, 'dict')

def _to_list(value: Any, delim: str) -> List[Any]:
    if isinstance(value, str):
        return parse_list_from_str(value, delim, JSON_MAX_SIZE)
    if is_iterable_not_string(value):
        return list(value)
    return [value]


def _build_collection(factory: Callable[[Iterable[Any]], Any], items: List[Any]) -> Any:
    if factory is list:
        return items
    return factory(items)


def _to_tuple(value: Any, delim: str) -> Tuple[Any, ...]:
    return _build_collection(tuple, _to_list(value, delim))

def _to_set(value: Any, delim: str) -> set:
    return _build_collection(set, _to_list(value, delim))

def _to_frozenset(value: Any, delim: str) -> frozenset:
    return _build_collection(frozenset, _to_list(value, delim))

def _to_bytes(value: Any) -> bytes:
    if isinstance(value, bytes):
        return value
    if isinstance(value, bytearray):
        return bytes(value)
    if isinstance(value, str):
        return value.encode(DEFAULT_ENCODING)
    if is_true_int(value):
        raise make_ambiguous_int_error(value)
    return bytes(value)

def _to_bytearray(value: Any) -> bytearray:
    if isinstance(value, bytearray):
        return value
    return bytearray(_to_bytes(value))

# ============================================================================
# Unified Type Dispatcher - O(1) dict lookup
# ============================================================================

def _make_no_opts_converter(fn: Callable[[Any], T]) -> Callable[..., T]:
    """Wrap converter that doesn't need opts/delim."""
    return lambda v, **_: fn(v)

def _make_delim_converter(fn: Callable[[Any, str], T]) -> Callable[..., T]:
    """Wrap converter that needs delim."""
    return lambda v, delim=DEFAULT_DELIMITER, **_: fn(v, delim)

def _make_opts_converter(fn: Callable[[Any, Dict[str, Any]], T]) -> Callable[..., T]:
    """Wrap converter that needs opts."""
    return lambda v, opts=None, **_: fn(v, opts or {})

_TYPE_CONVERTERS: Final[Dict[type, Callable[..., Any]]] = {  # pragma: no branch
    # Primitives
    str: lambda v, **_: str(v),
    int: _make_no_opts_converter(_to_int),
    float: _make_no_opts_converter(_to_float),
    bool: _make_no_opts_converter(_to_bool),
    Decimal: _make_no_opts_converter(_to_decimal),
    # Native collections
    dict: _make_no_opts_converter(_to_dict),
    list: _make_delim_converter(_to_list),
    tuple: _make_delim_converter(_to_tuple),
    set: _make_delim_converter(_to_set),
    frozenset: _make_delim_converter(_to_frozenset),
    # Binary types
    bytes: _make_no_opts_converter(_to_bytes),
    bytearray: _make_no_opts_converter(_to_bytearray),
    # Temporal types
    datetime.datetime: _make_opts_converter(_to_datetime),
    datetime.date: _make_no_opts_converter(_to_date),
    datetime.time: _make_no_opts_converter(_to_time),
}

# ============================================================================
# Built-in Strategy Registry
# ============================================================================


class _IdentityStrategy:
    def can_cast(self, ctx: CastContext) -> bool:
        if ctx.origin is not None:
            return False
        success, _ = _try_identity_cast(ctx.value, ctx.target)
        return success

    def cast(self, ctx: CastContext) -> Any:
        _success, result = _try_identity_cast(ctx.value, ctx.target)
        return result


class _OptionalNoneStrategy:
    def can_cast(self, ctx: CastContext) -> bool:
        return (
            ctx.value is None
            and ctx.origin is Union
            and type(None) in ctx.args
        )

    def cast(self, _ctx: CastContext) -> Any:
        return None


class _UnionStrategy:
    def can_cast(self, ctx: CastContext) -> bool:
        return ctx.origin is Union

    def cast(self, ctx: CastContext) -> Any:
        return _cast_union(ctx.value, ctx.args, ctx.delim, ctx.depth, ctx.opts)


class _GenericStrategy:
    def can_cast(self, ctx: CastContext) -> bool:
        return ctx.origin is not None and ctx.origin is not Union

    def cast(self, ctx: CastContext) -> Any:
        return _cast_generic(ctx.value, ctx.origin, ctx.args, ctx.delim, ctx.depth)


class _ConverterStrategy:
    def can_cast(self, ctx: CastContext) -> bool:
        return ctx.target in _TYPE_CONVERTERS

    def cast(self, ctx: CastContext) -> Any:
        converter = _TYPE_CONVERTERS[ctx.target]
        return converter(ctx.value, delim=ctx.delim, opts=ctx.opts)


class _FallbackStrategy:
    def can_cast(self, _ctx: CastContext) -> bool:
        return True

    def cast(self, ctx: CastContext) -> Any:
        try:
            return ctx.target(ctx.value)  # type: ignore[call-arg]
        except (TypeError, ValueError) as exc:
            target_name = getattr(ctx.target, '__name__', repr(ctx.target))
            raise make_cast_value_error(ctx.value, target_name) from exc


_builtin_strategy_registry: StrategyRegistry[Any] = StrategyRegistry()
_builtin_strategy_registry.register(_IdentityStrategy(), priority=60)
_builtin_strategy_registry.register(_OptionalNoneStrategy(), priority=50)
_builtin_strategy_registry.register(_UnionStrategy(), priority=40)
_builtin_strategy_registry.register(_GenericStrategy(), priority=30)
_builtin_strategy_registry.register(_ConverterStrategy(), priority=20)
_builtin_strategy_registry.register(_FallbackStrategy(), priority=10)

# ============================================================================
# Core Cast Function
# ============================================================================

if TYPE_CHECKING:
    @overload
    def cast(
        value: Any, target: Type[int], *, delim: str = DEFAULT_DELIMITER, **opts: Any
    ) -> int: ...

    @overload
    def cast(
        value: Any, target: Type[str], *, delim: str = DEFAULT_DELIMITER, **opts: Any
    ) -> str: ...

    @overload
    def cast(
        value: Any, target: Type[float], *, delim: str = DEFAULT_DELIMITER, **opts: Any
    ) -> float: ...

    @overload
    def cast(
        value: Any, target: Type[bool], *, delim: str = DEFAULT_DELIMITER, **opts: Any
    ) -> bool: ...

    @overload
    def cast(
        value: Any, target: Type[List[Any]], *, delim: str = DEFAULT_DELIMITER, **opts: Any
    ) -> List[Any]: ...

    @overload
    def cast(
        value: Any, target: Type[Dict[Any, Any]], *, delim: str = DEFAULT_DELIMITER, **opts: Any
    ) -> Dict[Any, Any]: ...

    @overload
    def cast(
        value: Any, target: Type[T], *, delim: str = DEFAULT_DELIMITER, **opts: Any
    ) -> T: ...

def _validate_cast_inputs(delim: str, depth: int) -> None:
    """Validate cast function inputs."""
    if depth > MAX_CAST_RECURSION_DEPTH:
        raise RecursionError(f'Cast recursion depth exceeded: {depth}')
    if depth == 0 and (not delim or len(delim) > MAX_DELIMITER_LENGTH):
        raise ValueError(
            f'Invalid delimiter: {delim!r}. Must be 1-{MAX_DELIMITER_LENGTH} characters'
        )

def _try_identity_cast(value: Any, target: Type[T]) -> Tuple[bool, T]:
    """Try identity cast (value already matches type). Returns (success, value)."""
    # Special case: datetime.datetime is instance of datetime.date
    # Must check datetime first to prevent incorrect early return
    if target is datetime.date and isinstance(value, datetime.datetime):
        return False, value  # type: ignore[return-value]

    try:
        if isinstance(value, target):
            return True, value
    except TypeError:
        # isinstance() can raise for generics on Python 3.6
        pass
    return False, value  # type: ignore[return-value]

def _cast_nested(
    value: Any,
    target: type,
    delim: str,
    depth: int,
    opts: Optional[Dict[str, Any]] = None,
) -> Any:
    options = opts or {}
    return cast(
        value,
        typing_cast(_CastTarget, target),
        delim=delim,
        _depth=depth + 1,
        **options,
    )

def cast(
    value: Any,
    target: Type[T],
    *,
    delim: str = DEFAULT_DELIMITER,
    _depth: int = 0,
    **opts: Any
) -> T:
    """Cast value to target type with intelligent conversion.

    Args:
        value: Value to convert
        target: Target type (supports generics: List[int], Dict[str, int], etc.)
        delim: Delimiter for collection strings (default: ',')
        _depth: Internal recursion depth counter (do not use)
        **opts: Type-specific options (e.g., tz for datetime)

    Returns:
        Converted value

    Raises:
        ValueError: Cannot convert value
        TypeError: Unsupported type
        RecursionError: Cast recursion depth exceeded

    Examples:
        >>> cast('123', int)
        123
        >>> cast('1,2,3', List[int])
        [1, 2, 3]
        >>> cast(None, Union[int, None])
        None

    """
    _validate_cast_inputs(delim, _depth)

    # Extract origin and args directly from type (Python 3.6+ compatible)
    origin = getattr(target, '__origin__', None)
    args = getattr(target, '__args__', ()) if origin else ()

    # Custom strategies (tried first - highest priority)
    for strategy in _custom_strategy_registry:
        try:
            if strategy.can_cast(value, target):
                return strategy.cast(value, target)
        except Exception:
            # Strategy check failed, try next
            pass

    canonical_target = _canonical_target(target)
    canonical_origin = _canonical_origin(origin)

    context = CastContext(
        value=value,
        target=canonical_target,
        origin=canonical_origin,
        args=args,
        delim=delim,
        depth=_depth,
        opts=opts,
    )

    for strategy in _builtin_strategy_registry:
        if strategy.can_cast(context):
            return strategy.cast(context)

    raise TypeError(f'Unsupported cast target: {target!r}')

# ============================================================================
# Union Type Handler
# ============================================================================

def _cast_union(value: Any, types: Tuple[type, ...], delim: str, depth: int,
                opts: Dict[str, Any]) -> Any:
    non_none = filter_none_types(types)

    if len(non_none) == 1:
        return _cast_nested(value, non_none[0], delim, depth, opts)

    errors = []
    for typ in non_none:
        try:
            return _cast_nested(value, typ, delim, depth, opts)
        except (ValueError, TypeError) as e:
            type_name = getattr(typ, '__name__', repr(typ))
            errors.append(f'{type_name}: {e}')

    raise make_union_cast_error(value, errors)

# ============================================================================
# Generic Type Handler
# ============================================================================

def _cast_collection_items(items: List[Any], target_type: type, delim: str, depth: int) -> List[
    Any]:
    """Cast each item in a collection to target type.

    Args:
        items: List of items to cast
        target_type: Target type for each item
        delim: Delimiter for nested collection parsing
        depth: Current recursion depth

    Returns:
        List of casted items

    """
    return [_cast_nested(item, target_type, delim, depth) for item in items]

def _cast_collection_generic(
    value: Any,
    args: Tuple[type, ...],
    delim: str,
    depth: int,
    factory: Callable[[Iterable[Any]], Any],
) -> Any:
    items = _to_list(value, delim)
    if has_type_args(args):
        items = _cast_collection_items(items, args[0], delim, depth)
    return _build_collection(factory, items)

def _cast_list_generic(value: Any, args: Tuple[type, ...], delim: str, depth: int) -> List[Any]:
    return typing_cast(List[Any], _cast_collection_generic(value, args, delim, depth, list))

def _cast_dict_generic(value: Any, args: Tuple[type, ...], delim: str, depth: int) -> Dict[Any, Any]:
    d = _to_dict(value)
    if args and len(args) == DICT_TYPE_ARGS:
        return {
            _cast_nested(k, args[0], delim, depth): _cast_nested(
                v, args[1], delim, depth
            )
            for k, v in d.items()
        }
    return d

def _cast_tuple_generic(value: Any, args: Tuple[type, ...], delim: str, depth: int) -> Tuple[
    Any, ...]:
    if args and len(args) > 1 and args[1] is not Ellipsis:
        raise TypeError(
            'Heterogeneous tuples are not supported; use Tuple[T, ...]'
        )
    return typing_cast(
        Tuple[Any, ...],
        _cast_collection_generic(value, args, delim, depth, tuple),
    )

def _cast_set_generic(value: Any, args: Tuple[type, ...], delim: str, depth: int) -> set:
    return typing_cast(set, _cast_collection_generic(value, args, delim, depth, set))

def _cast_frozenset_generic(value: Any, args: Tuple[type, ...], delim: str,
                            depth: int) -> frozenset:
    return typing_cast(
        frozenset,
        _cast_collection_generic(value, args, delim, depth, frozenset),
    )

_GENERIC_CONVERTERS: Final[Dict[type, Callable[..., Any]]] = {
    # Native types
    list: _cast_list_generic,
    dict: lambda v, a, de, d: _cast_dict_generic(v, a, de, d),
    tuple: _cast_tuple_generic,
    set: _cast_set_generic,
    frozenset: _cast_frozenset_generic,
}

def _cast_generic(value: Any, origin: type, args: Tuple[type, ...], delim: str, depth: int) -> Any:
    converter = _GENERIC_CONVERTERS.get(origin)
    if converter:
        return converter(value, args, delim, depth)
    raise TypeError(f'Unsupported generic: {origin}')


