"""Value casting utilities for configuration inputs.

Responsibility: Cast strings and values into typed forms so config inputs normalize.
Usage: Use when normalizing configuration values.
Boundary: No schema inference or IO.
"""

# ============================================================================
# Imports
# ============================================================================

from contextlib import suppress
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

import di_effect_stdlib.casting.strategies as casting_strategies
from di_effect_core.normalize.delimiter import normalize_delimiter
from di_effect_core.result.base import Result
from di_effect_core.result.outcomes import Success
from di_effect_core.result.safe import attempt
from di_effect_core.types import T
from di_effect_stdlib.constants.limits import MAX_CAST_RECURSION_DEPTH
from di_effect_stdlib.constants.strings import DEFAULT_DELIMITER

# ============================================================================
# Types and Constants
# ============================================================================

_TYPING_ALIAS_MAP: Final[Dict[object, type]] = {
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


@overload
def cast(
    value: object, target: Type[int], *, delim: str = DEFAULT_DELIMITER, **opts: object
) -> int:
    """Cast a value to int."""


@overload
def cast(
    value: object, target: Type[str], *, delim: str = DEFAULT_DELIMITER, **opts: object
) -> str:
    """Cast a value to str."""


@overload
def cast(
    value: object, target: Type[float], *, delim: str = DEFAULT_DELIMITER, **opts: object
) -> float:
    """Cast a value to float."""


@overload
def cast(
    value: object, target: Type[List[object]], *, delim: str = DEFAULT_DELIMITER, **opts: object
) -> List[object]:
    """Cast a value to list."""


@overload
def cast(
    value: object,
    target: Type[Dict[object, object]],
    *,
    delim: str = DEFAULT_DELIMITER,
    **opts: object,
) -> Dict[object, object]:
    """Cast a value to dict."""


@overload
def cast(value: object, target: Type[T], *, delim: str = DEFAULT_DELIMITER, **opts: object) -> T:
    """Cast a value to a typed target."""


def cast(
    value: object,
    target: Type[T],
    *,
    delim: str = DEFAULT_DELIMITER,
    _depth: int = 0,
    **opts: object,
) -> T:
    """Cast value to target type with intelligent conversion."""
    _validate_cast_inputs(delim, _depth)

    origin = getattr(target, '__origin__', None)
    args = getattr(target, '__args__', ()) if origin else ()

    for strategy in casting_strategies.CUSTOM_STRATEGY_REGISTRY:
        with suppress(*_CAST_STRATEGY_EXCEPTIONS):
            if strategy.can_cast(value, target):
                return typing_cast(T, strategy.cast(value, target))

    canonical_target = _canonical_target(target)
    canonical_origin = _canonical_origin(origin)

    context = casting_strategies.CastContext(
        value=value,
        target=canonical_target,
        origin=canonical_origin,
        args=args,
        delim=delim,
        depth=_depth,
        opts=opts,
        caster=_cast_nested,
    )

    casting_strategies.ensure_builtin_strategies()
    for strategy in casting_strategies.BUILTIN_STRATEGY_REGISTRY:
        if strategy.can_cast(context):
            return typing_cast(T, strategy.cast(context))

    raise TypeError(f'Unsupported cast target: {target!r}')


def cast_result(
    value: object,
    target: Type[T],
    *,
    delimiter: str = DEFAULT_DELIMITER,
    _depth: int = 0,
    **options: object,
) -> Result[Exception, T]:
    """Cast and capture exceptions as Result."""
    return typing_cast(
        Result[Exception, T],
        attempt(
            cast,
            value,
            target,
            delim=delimiter,
            _depth=_depth,
            **options,
        ),
    )


def try_cast(
    value: object,
    target: Type[T],
    *,
    delimiter: str = DEFAULT_DELIMITER,
    default: object = None,
    _depth: int = 0,
    **options: object,
) -> object:
    """Cast value and return default when conversion fails."""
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


def _canonical_target(target: type) -> type:
    """Canonicalize a target type alias."""
    return _TYPING_ALIAS_MAP.get(target, target)


def _canonical_origin(origin: object) -> object:
    """Canonicalize a generic origin."""
    return _TYPING_ALIAS_MAP.get(origin, origin)


def _validate_cast_inputs(delim: str, depth: int) -> None:
    """Validate cast inputs."""
    if depth > MAX_CAST_RECURSION_DEPTH:
        raise RecursionError(f'Cast recursion depth exceeded: {depth}')
    if depth == 0:
        normalize_delimiter(delim)


def _cast_nested(
    value: object,
    target: object,
    delim: str,
    depth: int,
    opts: Optional[Dict[str, object]] = None,
) -> object:
    """Cast a nested value using the shared cast entrypoint."""
    options = opts or {}
    return cast(
        value,
        typing_cast(Type[object], target),
        delim=delim,
        _depth=depth + 1,
        **options,
    )
