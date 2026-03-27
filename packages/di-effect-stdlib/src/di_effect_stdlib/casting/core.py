"""Value casting utilities for configuration inputs.

Responsibility: Cast strings and values into typed forms so config inputs normalize.
Usage: Use when normalizing configuration values.
Boundary: No schema inference or IO.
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
from typing import cast as typing_cast
from typing import overload

from typing_extensions import Final

from di_effect_core.normalize.delimiter import normalize_delimiter
from di_effect_core.result.base import Result
from di_effect_core.result.outcomes import Success
from di_effect_core.result.safe import attempt
from di_effect_core.types import T
from di_effect_stdlib.casting.strategies import CastContext
from di_effect_stdlib.casting.strategies import _builtin_strategy_registry
from di_effect_stdlib.casting.strategies import _cast_dict_generic as _cast_dict_generic_impl
from di_effect_stdlib.casting.strategies import (
    _cast_frozenset_generic as _cast_frozenset_generic_impl,
)
from di_effect_stdlib.casting.strategies import _cast_list_generic as _cast_list_generic_impl
from di_effect_stdlib.casting.strategies import _cast_set_generic as _cast_set_generic_impl
from di_effect_stdlib.casting.strategies import _cast_tuple_generic as _cast_tuple_generic_impl
from di_effect_stdlib.casting.strategies import _custom_strategy_registry
from di_effect_stdlib.casting.strategies import _ensure_builtin_strategies
from di_effect_stdlib.constants.limits import MAX_CAST_RECURSION_DEPTH
from di_effect_stdlib.constants.strings import DEFAULT_DELIMITER

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'cast',
    'cast_result',
    'try_cast',
]

# ============================================================================
# Types and Constants
# ============================================================================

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
_CAST_STRATEGY_EXCEPTIONS = (AttributeError, RuntimeError, TypeError, ValueError)

# ============================================================================
# Public API
# ============================================================================

if TYPE_CHECKING:

    @overload
    def cast(value: Any, target: Type[int], *, delim: str = DEFAULT_DELIMITER, **opts: Any) -> int:
        """Cast to int.

        Args:
            value (Any): Value to convert.
            target (Type[int]): Target type.
            delim (str): Delimiter for collection strings.
            **opts (Any): Type-specific options.

        Returns:
            int: Converted value.
        """
        ...

    @overload
    def cast(value: Any, target: Type[str], *, delim: str = DEFAULT_DELIMITER, **opts: Any) -> str:
        """Cast to str.

        Args:
            value (Any): Value to convert.
            target (Type[str]): Target type.
            delim (str): Delimiter for collection strings.
            **opts (Any): Type-specific options.

        Returns:
            str: Converted value.
        """
        ...

    @overload
    def cast(
        value: Any, target: Type[float], *, delim: str = DEFAULT_DELIMITER, **opts: Any
    ) -> float:
        """Cast to float.

        Args:
            value (Any): Value to convert.
            target (Type[float]): Target type.
            delim (str): Delimiter for collection strings.
            **opts (Any): Type-specific options.

        Returns:
            float: Converted value.
        """
        ...

    @overload
    def cast(
        value: Any, target: Type[List[Any]], *, delim: str = DEFAULT_DELIMITER, **opts: Any
    ) -> List[Any]:
        """Cast to list.

        Args:
            value (Any): Value to convert.
            target (Type[List[Any]]): Target type.
            delim (str): Delimiter for collection strings.
            **opts (Any): Type-specific options.

        Returns:
            List[Any]: Converted value.
        """
        ...

    @overload
    def cast(
        value: Any, target: Type[Dict[Any, Any]], *, delim: str = DEFAULT_DELIMITER, **opts: Any
    ) -> Dict[Any, Any]:
        """Cast to dict.

        Args:
            value (Any): Value to convert.
            target (Type[Dict[Any, Any]]): Target type.
            delim (str): Delimiter for collection strings.
            **opts (Any): Type-specific options.

        Returns:
            Dict[Any, Any]: Converted value.
        """
        ...

    @overload
    def cast(value: Any, target: Type[T], *, delim: str = DEFAULT_DELIMITER, **opts: Any) -> T:
        """Cast to a typed target.

        Args:
            value (Any): Value to convert.
            target (Type[T]): Target type.
            delim (str): Delimiter for collection strings.
            **opts (Any): Type-specific options.

        Returns:
            T: Converted value.
        """
        ...


def cast(
    value: Any, target: Type[T], *, delim: str = DEFAULT_DELIMITER, _depth: int = 0, **opts: Any
) -> T:
    """Cast value to target type with intelligent conversion.

    Args:
        value (Any): Value to convert.
        target (Type[T]): Target type (supports generics such as ``List[int]``).
        delim (str): Delimiter for collection strings.
        _depth (int): Internal recursion depth counter.
        **opts (Any): Type-specific options such as timezone hints.

    Returns:
        T: Converted value.

    Raises:
        TypeError: If the target type is unsupported.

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
                return typing_cast(T, strategy.cast(value, target))
        except _CAST_STRATEGY_EXCEPTIONS:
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
            return typing_cast(T, strategy.cast(context))

    raise TypeError(f'Unsupported cast target: {target!r}')


def cast_result(
    value: Any,
    target: Type[T],
    *,
    delimiter: str = DEFAULT_DELIMITER,
    _depth: int = 0,
    **options: Any,
) -> Result[Exception, T]:
    """Cast and capture exceptions as Result.

    Args:
        value (Any): Value to convert.
        target (Type[T]): Target type.
        delimiter (str): Delimiter for collection strings.
        _depth (int): Internal recursion depth counter.
        **options (Any): Type-specific options.

    Returns:
        Result[Exception, T]: Result containing the cast value or failure.

    Examples:
        >>> result = cast_result('123', int)
    """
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
    **options: Any,
) -> Any:
    """Cast value and return default when conversion fails.

    Args:
        value (Any): Value to convert.
        target (Type[T]): Target type.
        delimiter (str): Delimiter for collection strings.
        default (Any): Default value to return when casting fails.
        _depth (int): Internal recursion depth counter.
        **options (Any): Type-specific options.

    Returns:
        Any: Cast value or the default.

    Examples:
        >>> value = try_cast('abc', int, default=0)
    """
    result = cast_result(
        value,
        target,
        delimiter=delimiter,
        _depth=_depth,
        **options,
    )
    if isinstance(result, Success):
        return result.value
    return default


# ============================================================================
# Private Helpers
# ============================================================================


def _canonical_target(target: Type[Any]) -> Type[Any]:
    """Canonicalize a target type alias.

    Args:
        target (Type[Any]): Target type to normalize.

    Returns:
        Type[Any]: Canonicalized target type.
    """
    return typing_cast(Type[Any], _TYPING_ALIAS_MAP.get(target, target))


def _canonical_origin(origin: Any) -> Any:
    """Canonicalize a generic origin.

    Args:
        origin (Any): Generic origin to normalize.

    Returns:
        Any: Canonicalized origin.
    """
    return _TYPING_ALIAS_MAP.get(origin, origin)


def _validate_cast_inputs(delim: str, depth: int) -> None:
    """Validate cast inputs.

    Args:
        delim (str): Delimiter for collection strings.
        depth (int): Current recursion depth.

    Raises:
        RecursionError: When cast recursion exceeds the supported depth.
    """
    if depth > MAX_CAST_RECURSION_DEPTH:
        raise RecursionError(f'Cast recursion depth exceeded: {depth}')
    if depth == 0:
        normalize_delimiter(delim)


def _cast_nested(
    value: Any,
    target: type,
    delim: str,
    depth: int,
    opts: Optional[Dict[str, Any]] = None,
) -> Any:
    """Cast a nested value using the shared cast entrypoint.

    Args:
        value (Any): Value to convert.
        target (type): Target type.
        delim (str): Delimiter for collection strings.
        depth (int): Current recursion depth.
        opts (Optional[Dict[str, Any]]): Optional cast options.

    Returns:
        Any: Converted nested value.
    """
    options = opts or {}
    return cast(
        value,
        typing_cast(_CastTarget, target),
        delim=delim,
        _depth=depth + 1,
        **options,
    )


def _cast_list_generic(value: Any, args: tuple, delim: str, depth: int) -> List[Any]:
    """Cast a generic list value.

    Args:
        value (Any): Value to convert.
        args (tuple): Generic element type arguments.
        delim (str): Delimiter for collection strings.
        depth (int): Current recursion depth.

    Returns:
        List[Any]: Converted list value.
    """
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
    """Cast a generic dict value.

    Args:
        value (Any): Value to convert.
        args (tuple): Generic key/value type arguments.
        delim (str): Delimiter for collection strings.
        depth (int): Current recursion depth.

    Returns:
        Dict[Any, Any]: Converted dict value.
    """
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
    """Cast a generic tuple value.

    Args:
        value (Any): Value to convert.
        args (tuple): Generic element type arguments.
        delim (str): Delimiter for collection strings.
        depth (int): Current recursion depth.

    Returns:
        Tuple[Any, ...]: Converted tuple value.
    """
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
    """Cast a generic set value.

    Args:
        value (Any): Value to convert.
        args (tuple): Generic element type arguments.
        delim (str): Delimiter for collection strings.
        depth (int): Current recursion depth.

    Returns:
        set: Converted set value.
    """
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
    """Cast a generic frozenset value.

    Args:
        value (Any): Value to convert.
        args (tuple): Generic element type arguments.
        delim (str): Delimiter for collection strings.
        depth (int): Current recursion depth.

    Returns:
        frozenset: Converted frozenset value.
    """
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
