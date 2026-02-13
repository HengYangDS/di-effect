"""Zero-overhead type casting with intelligent conversion strategies.

Supports primitives, collections, temporal types, generics, and Union types
using direct type identity checks and categorized dispatchers.

Architecture:
    Fast paths (type identity, Optional) -> Union/Generic handlers ->
    Type dispatchers (4 categories) -> Fallback (constructor)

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
    >>> result = cast(
    ...     '550e8400-e29b-41d4-a716-446655440000',
    ...     uuid.UUID,
    ... )
    >>> assert isinstance(result, uuid.UUID)

Manual Registration (Alternative):
    >>> register_cast_strategy(MyStrategy())

Notes:
    - Union order matters: Union[str, int]("123") -> "123",
      Union[int, str]("123") -> 123
    - Heterogeneous tuples unsupported: use Tuple[T, ...]
      not Tuple[int, str]
    - Strict validation: "123.9" -> int raises ValueError (has fractional part)

"""

# ============================================================================
# Imports
# ============================================================================

from typing import TYPE_CHECKING
from typing import Any
from typing import Dict
from typing import FrozenSet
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

from di_effect_stdlib.constants import DEFAULT_DELIMITER
from di_effect_stdlib.constants import MAX_CAST_RECURSION_DEPTH
from di_effect_core.normalize import normalize_delimiter
from di_effect_core.result.core import Result
from di_effect_core.result.safe import attempt
from di_effect_core.strategies import StrategyRegistry  # noqa: F401
from di_effect_stdlib.casting_converters import _to_bool  # noqa: F401
from di_effect_stdlib.casting_converters import _to_bytearray  # noqa: F401
from di_effect_stdlib.casting_converters import _to_bytes  # noqa: F401
from di_effect_stdlib.casting_converters import _to_decimal  # noqa: F401
from di_effect_stdlib.casting_converters import _to_dict  # noqa: F401
from di_effect_stdlib.casting_converters import _to_float  # noqa: F401
from di_effect_stdlib.casting_converters import _to_int  # noqa: F401
from di_effect_stdlib.casting_converters import _to_list  # noqa: F401
from di_effect_stdlib.casting_converters import _to_tuple  # noqa: F401
from di_effect_stdlib.casting_strategies import CastContext
from di_effect_stdlib.casting_strategies import CastStrategyBase
from di_effect_stdlib.casting_strategies import list_cast_strategies
from di_effect_stdlib.casting_strategies import register_cast_strategy
from di_effect_stdlib.casting_strategies import reset_cast_strategies
from di_effect_stdlib.casting_strategies import _cast_dict_generic as _cast_dict_generic_impl
from di_effect_stdlib.casting_strategies import _cast_frozenset_generic as _cast_frozenset_generic_impl
from di_effect_stdlib.casting_strategies import _cast_list_generic as _cast_list_generic_impl
from di_effect_stdlib.casting_strategies import _cast_set_generic as _cast_set_generic_impl
from di_effect_stdlib.casting_strategies import _cast_tuple_generic as _cast_tuple_generic_impl
from di_effect_stdlib.casting_strategies import _ensure_builtin_strategies
from di_effect_stdlib.casting_strategies import _builtin_strategy_registry
from di_effect_stdlib.casting_strategies import _custom_strategy_registry
from di_effect_stdlib.casting_strategies import _try_identity_cast  # noqa: F401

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
# Typing Helpers
# ============================================================================

T = TypeVar('T')

if TYPE_CHECKING:
    _CastTarget = Type[T]  # Strict at dev time
else:
    _CastTarget = Any  # Flexible at runtime

_TYPING_ALIAS_MAP: Final[Dict[Any, type]] = {
    Dict: dict,
    List: list,
    Tuple: tuple,
    Set: set,
    FrozenSet: frozenset,
}

# ============================================================================
# Public API: Casting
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
        value: Any,
        target: Type[List[Any]],
        *,
        delim: str = DEFAULT_DELIMITER,
        **opts: Any
    ) -> List[Any]: ...

    @overload
    def cast(
        value: Any,
        target: Type[Dict[Any, Any]],
        *,
        delim: str = DEFAULT_DELIMITER,
        **opts: Any
    ) -> Dict[Any, Any]: ...

    @overload
    def cast(
        value: Any, target: Type[T], *, delim: str = DEFAULT_DELIMITER, **opts: Any
    ) -> T: ...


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

    origin = getattr(target, '__origin__', None)
    args = getattr(target, '__args__', ()) if origin else ()

    for strategy in _custom_strategy_registry:
        try:
            if strategy.can_cast(value, target):
                return strategy.cast(value, target)
        except (AttributeError, TypeError, ValueError):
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
        caster=_cast_nested,
    )

    _ensure_builtin_strategies()
    for strategy in _builtin_strategy_registry:
        if strategy.can_cast(context):
            return strategy.cast(context)

    raise TypeError('Unsupported cast target: {0!r}'.format(target))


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


def _canonical_target(target: Type[Any]) -> Type[Any]:
    return typing_cast(Type[Any], _TYPING_ALIAS_MAP.get(target, target))


def _canonical_origin(origin: Any) -> Any:
    return _TYPING_ALIAS_MAP.get(origin, origin)


def _validate_cast_inputs(delim: str, depth: int) -> None:
    if depth > MAX_CAST_RECURSION_DEPTH:
        raise RecursionError('Cast recursion depth exceeded: {0}'.format(depth))
    if depth == 0:
        normalize_delimiter(delim)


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


def _cast_list_generic(value: Any, args: tuple, delim: str, depth: int) -> List[Any]:
    context = CastContext(
        value=value,
        target=list,
        origin=list,
        args=args,
        delim=delim,
        depth=depth,
        opts={},
        caster=_cast_nested,
    )
    return _cast_list_generic_impl(context)


def _cast_dict_generic(value: Any, args: tuple, delim: str, depth: int) -> Dict[Any, Any]:
    context = CastContext(
        value=value,
        target=dict,
        origin=dict,
        args=args,
        delim=delim,
        depth=depth,
        opts={},
        caster=_cast_nested,
    )
    return _cast_dict_generic_impl(context)


def _cast_tuple_generic(value: Any, args: tuple, delim: str, depth: int) -> Tuple[Any, ...]:
    context = CastContext(
        value=value,
        target=tuple,
        origin=tuple,
        args=args,
        delim=delim,
        depth=depth,
        opts={},
        caster=_cast_nested,
    )
    return _cast_tuple_generic_impl(context)


def _cast_set_generic(value: Any, args: tuple, delim: str, depth: int) -> set:
    context = CastContext(
        value=value,
        target=set,
        origin=set,
        args=args,
        delim=delim,
        depth=depth,
        opts={},
        caster=_cast_nested,
    )
    return _cast_set_generic_impl(context)


def _cast_frozenset_generic(value: Any, args: tuple, delim: str, depth: int) -> frozenset:
    context = CastContext(
        value=value,
        target=frozenset,
        origin=frozenset,
        args=args,
        delim=delim,
        depth=depth,
        opts={},
        caster=_cast_nested,
    )
    return _cast_frozenset_generic_impl(context)
