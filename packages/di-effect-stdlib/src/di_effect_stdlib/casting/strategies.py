"""Casting strategy helpers for conversion policies.

Responsibility: Define strategies for casting behavior so behavior stays consistent.
Usage: Use when selecting conversion strategies.
Boundary: No external adapters.
"""

# ============================================================================
# Imports
# ============================================================================

import datetime
from typing import Any
from typing import Callable
from typing import Dict
from typing import Iterable
from typing import List
from typing import Tuple
from typing import Type
from typing import Union
from typing import cast as typing_cast

from typing_extensions import Final

from di_effect_compat.attrs import frozen
from di_effect_core.policy.strategies import StrategyRegistry
from di_effect_stdlib.casting.converters import _TYPE_CONVERTERS
from di_effect_stdlib.casting.converters import _build_collection
from di_effect_stdlib.casting.converters import _to_dict
from di_effect_stdlib.casting.converters import _to_list
from di_effect_stdlib.constants.types import DICT_TYPE_ARGS
from di_effect_stdlib.typeguards.errors import make_cast_value_error
from di_effect_stdlib.typeguards.errors import make_union_cast_error
from di_effect_stdlib.typeguards.lists import filter_none_types
from di_effect_stdlib.typeguards.typing import has_type_args

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'CastContext',
    'CastStrategyBase',
    'list_cast_strategies',
    'register_cast_strategy',
    'reset_cast_strategies',
]

# ============================================================================
# Types and Constants
# ============================================================================

_NestedCaster = Callable[[Any, Type[Any], str, int, Dict[str, Any]], Any]
_CAST_STRATEGY_EXCEPTIONS = (TypeError, ValueError)

# ============================================================================
# Public API
# ============================================================================


@frozen
class CastContext:
    """Precomputed context for strategy dispatch.

    Attributes:
        value (Any): Stored value.
        target (Type[Any]): Stored target.
        origin (Any): Stored origin.
        args (Tuple[Any, ...]): Stored args.
        delim (str): Stored delim.
        depth (int): Stored depth.
        opts (Dict[str, Any]): Stored opts.
        caster (_NestedCaster): Stored caster.
    """

    value: Any
    target: Type[Any]
    origin: Any
    args: Tuple[Any, ...]
    delim: str
    depth: int
    opts: Dict[str, Any]
    caster: _NestedCaster


class CastStrategyBase:
    """Base class for cast strategies with auto-registration.

    Subclasses are automatically registered unless register=False is specified.
    This eliminates boilerplate and follows the pattern used by Django models
    and Flask blueprints.

    Examples:
        >>> import uuid
        >>> from di_effect_stdlib.casting.core import cast
        >>> from di_effect_stdlib.casting.strategies import CastStrategyBase
        >>>
        >>> # Auto-registration on class definition
        >>> class UUIDCastStrategy(CastStrategyBase):
        ...     def can_cast(self, value, target):
        ...         return target is uuid.UUID and isinstance(value, str)
        ...
        ...     def cast(self, value, target):
        ...         return uuid.UUID(value)
        >>> # No manual registration needed - works immediately!
        >>> result = cast(
        ...     '550e8400-e29b-41d4-a716-446655440000',
        ...     uuid.UUID,
        ... )
        >>> assert isinstance(result, uuid.UUID)

        >>> # Opt-out of auto-registration for abstract base classes
        >>> class AbstractStrategy(CastStrategyBase, register=False):
        ...     '''Not registered - use as base for concrete strategies'''
        ...
        ...     def can_cast(self, value, target):
        ...         raise NotImplementedError
        ...
        ...     def cast(self, value, target):
        ...         raise NotImplementedError
    """

    __slots__ = ()

    def __init_subclass__(cls, register: bool = True, priority: int = 0, **kwargs: Any) -> None:
        """Auto-register subclasses as cast strategies (PEP 487).

        Args:
            register (bool): If True (default), automatically register this strategy. Set to False for abstract base classes.
            priority (int): Priority for the strategy when auto-registered.
            **kwargs (Any): Additional keyword arguments for super().__init_subclass__.
        """
        super().__init_subclass__(**kwargs)
        if register:
            register_cast_strategy(cls(), priority=priority)

    def can_cast(self, value: Any, target: type) -> bool:
        """Check if this strategy can convert value to target type.

        Args:
            value (Any): The value to potentially cast.
            target (type): The target type to cast to.

        Returns:
            bool: True if this strategy can handle the conversion, False otherwise.

        Raises:
            NotImplementedError: Raised when the operation fails.
        """
        raise NotImplementedError(f'{type(self).__name__} must implement can_cast()')

    def cast(self, value: Any, target: type) -> Any:
        """Convert value to target type.

        Args:
            value (Any): The value to cast.
            target (type): The target type to cast to.

        Returns:
            Any: The converted value.

        Raises:
            NotImplementedError: Raised when the operation fails.
        """
        raise NotImplementedError(f'{type(self).__name__} must implement cast()')


def register_cast_strategy(strategy: Any, *, priority: int = 0) -> None:
    """Register a custom cast strategy (Open/Closed Principle).

    Allows extending cast() with custom type conversions without modifying
    core code. Strategies are tried by priority, then reverse registration order.

    Args:
        strategy (Any): Object implementing CastStrategy protocol: - can_cast(value: Any, target: type) -> bool - cast(value: Any, target: type) -> Any
        priority (int): Strategy priority (higher runs first).

    Example:
        >>> import uuid
        >>> from di_effect_stdlib.casting.core import cast
        >>> from di_effect_stdlib.casting.strategies import register_cast_strategy
        >>>
        >>> class UUIDCastStrategy:
        ...     def can_cast(self, value, target):
        ...         return target is uuid.UUID and isinstance(value, str)
        ...
        ...     def cast(self, value, target):
        ...         return uuid.UUID(value)
        >>>
        >>> register_cast_strategy(UUIDCastStrategy())
        >>> result = cast(
        ...     '550e8400-e29b-41d4-a716-446655440000',
        ...     uuid.UUID,
        ... )
        >>> isinstance(result, uuid.UUID)
        True

    Related: implement can_cast/cast or subclass CastStrategyBase.
    """
    _custom_strategy_registry.register(strategy, priority=priority)


def list_cast_strategies() -> List[Any]:
    """Return registered strategies in execution order (priority + LIFO).

    Returns:
        List[Any]: Computed result.
    """
    return _custom_strategy_registry.snapshot()


def reset_cast_strategies(strategies: Iterable[Any] = ()) -> None:
    """Reset registry to the provided strategies.

    Args:
        strategies (Iterable[Any]): Iterable of strategies to register.
    """
    _custom_strategy_registry.reset(strategies)


# ============================================================================
# Private Helpers
# ============================================================================


def _try_identity_cast(value: Any, target: Type[Any]) -> Tuple[bool, Any]:
    """Try identity cast (value already matches type).

    Args:
        value (Any): Input value.
        target (Type[Any]): Input target.

    Returns:
        Tuple[bool, Any]: (success, value).
    """
    if target is datetime.date and isinstance(value, datetime.datetime):
        return False, value
    if isinstance(value, bool) and target in (int, float):
        return False, value

    try:
        if isinstance(value, target):
            return True, value
    except TypeError:
        pass
    return False, value


def _cast_union(ctx: CastContext) -> Any:
    """Cast union.

    Args:
        ctx (CastContext): Input ctx.

    Returns:
        Any: Computed result.

    Raises:
        make_union_cast_error: Raised when the operation fails.
    """
    non_none = filter_none_types(ctx.args)

    if len(non_none) == 1:
        return ctx.caster(ctx.value, non_none[0], ctx.delim, ctx.depth, ctx.opts)

    errors = []
    for typ in non_none:
        try:
            return ctx.caster(ctx.value, typ, ctx.delim, ctx.depth, ctx.opts)
        except _CAST_STRATEGY_EXCEPTIONS as exc:
            type_name = getattr(typ, '__name__', repr(typ))
            errors.append(f'{type_name}: {exc}')

    raise make_union_cast_error(ctx.value, errors)


def _cast_collection_items(
    ctx: CastContext,
    items: List[Any],
    target_type: type,
) -> List[Any]:
    """Cast collection items.

    Args:
        ctx (CastContext): Input ctx.
        items (List[Any]): Input items.
        target_type (type): Input target type.

    Returns:
        List[Any]: Computed result.
    """
    return [ctx.caster(item, target_type, ctx.delim, ctx.depth, ctx.opts) for item in items]


def _cast_collection_generic(
    ctx: CastContext,
    factory: Callable[[Iterable[Any]], Any],
) -> Any:
    """Cast collection generic.

    Args:
        ctx (CastContext): Input ctx.
        factory (Callable[[Iterable[Any]], Any]): Input factory.

    Returns:
        Any: Computed result.
    """
    items = _to_list(ctx.value, ctx.delim)
    if has_type_args(ctx.args):
        items = _cast_collection_items(ctx, items, ctx.args[0])
    return _build_collection(factory, items)


def _cast_list_generic(ctx: CastContext) -> List[Any]:
    """Cast list generic.

    Args:
        ctx (CastContext): Input ctx.

    Returns:
        List[Any]: Computed result.
    """
    return typing_cast(List[Any], _cast_collection_generic(ctx, list))


def _cast_dict_generic(ctx: CastContext) -> Dict[Any, Any]:
    """Cast dict generic.

    Args:
        ctx (CastContext): Input ctx.

    Returns:
        Dict[Any, Any]: Computed result.
    """
    result = _to_dict(ctx.value)
    if ctx.args and len(ctx.args) == DICT_TYPE_ARGS:
        return {
            ctx.caster(k, ctx.args[0], ctx.delim, ctx.depth, ctx.opts): ctx.caster(
                v, ctx.args[1], ctx.delim, ctx.depth, ctx.opts
            )
            for k, v in result.items()
        }
    return result


def _cast_tuple_generic(ctx: CastContext) -> Tuple[Any, ...]:
    """Cast tuple generic.

    Args:
        ctx (CastContext): Input ctx.

    Returns:
        Tuple[Any, ...]: Computed result.

    Raises:
        TypeError: Raised when the operation fails.
    """
    if ctx.args and len(ctx.args) > 1 and ctx.args[1] is not Ellipsis:
        raise TypeError('Heterogeneous tuples are not supported; use Tuple[T, ...]')
    return typing_cast(
        Tuple[Any, ...],
        _cast_collection_generic(ctx, tuple),
    )


def _cast_set_generic(ctx: CastContext) -> set:
    """Cast set generic.

    Args:
        ctx (CastContext): Input ctx.

    Returns:
        set: Computed result.
    """
    return typing_cast(set, _cast_collection_generic(ctx, set))


def _cast_frozenset_generic(ctx: CastContext) -> frozenset:
    """Cast frozenset generic.

    Args:
        ctx (CastContext): Input ctx.

    Returns:
        frozenset: Computed result.
    """
    return typing_cast(frozenset, _cast_collection_generic(ctx, frozenset))


def _cast_generic(ctx: CastContext) -> Any:
    """Cast generic.

    Args:
        ctx (CastContext): Input ctx.

    Returns:
        Any: Computed result.

    Raises:
        TypeError: Raised when the operation fails.
    """
    converter = _GENERIC_CONVERTERS.get(ctx.origin)
    if converter:
        return converter(ctx)
    raise TypeError(f'Unsupported generic: {ctx.origin}')


class _IdentityStrategy:
    def can_cast(self, ctx: CastContext) -> bool:
        """Return True when value already matches the target type.

        Args:
            ctx (CastContext): Casting context.

        Returns:
            bool: True when the strategy can handle the context.
        """
        if ctx.origin is not None:
            return False
        success, _ = _try_identity_cast(ctx.value, ctx.target)
        return success

    def cast(self, ctx: CastContext) -> Any:
        """Return the input value unchanged when it matches the target.

        Args:
            ctx (CastContext): Casting context.

        Returns:
            Any: Cast result.
        """
        _success, result = _try_identity_cast(ctx.value, ctx.target)
        return result


class _OptionalNoneStrategy:
    def can_cast(self, ctx: CastContext) -> bool:
        """Return True when target allows None and value is None.

        Args:
            ctx (CastContext): Casting context.

        Returns:
            bool: True when the strategy can handle the context.
        """
        return ctx.value is None and ctx.origin is Union and type(None) in ctx.args

    def cast(self, _ctx: CastContext) -> Any:
        """Return None for optional targets.

        Args:
            _ctx (CastContext): Casting context.

        Returns:
            Any: Cast result.
        """
        return None


class _UnionStrategy:
    def can_cast(self, ctx: CastContext) -> bool:
        """Return True when target is a Union.

        Args:
            ctx (CastContext): Casting context.

        Returns:
            bool: True when the strategy can handle the context.
        """
        return ctx.origin is Union

    def cast(self, ctx: CastContext) -> Any:
        """Attempt union casts until one succeeds.

        Args:
            ctx (CastContext): Casting context.

        Returns:
            Any: Cast result.
        """
        return _cast_union(ctx)


class _GenericStrategy:
    def can_cast(self, ctx: CastContext) -> bool:
        """Return True when target is a supported generic.

        Args:
            ctx (CastContext): Casting context.

        Returns:
            bool: True when the strategy can handle the context.
        """
        return ctx.origin is not None and ctx.origin is not Union

    def cast(self, ctx: CastContext) -> Any:
        """Cast generic collections using registered converters.

        Args:
            ctx (CastContext): Casting context.

        Returns:
            Any: Cast result.
        """
        return _cast_generic(ctx)


class _ConverterStrategy:
    def can_cast(self, ctx: CastContext) -> bool:
        """Return True when a converter exists for the target type.

        Args:
            ctx (CastContext): Casting context.

        Returns:
            bool: True when the strategy can handle the context.
        """
        return ctx.target in _TYPE_CONVERTERS

    def cast(self, ctx: CastContext) -> Any:
        """Convert value using a registered converter.

        Args:
            ctx (CastContext): Casting context.

        Returns:
            Any: Cast result.
        """
        converter = _TYPE_CONVERTERS[ctx.target]
        return converter(ctx.value, delim=ctx.delim, opts=ctx.opts)


class _FallbackStrategy:
    def can_cast(self, _ctx: CastContext) -> bool:
        """Always return True as a fallback strategy.

        Args:
            _ctx (CastContext): Casting context.

        Returns:
            bool: True when the strategy can handle the context.
        """
        return True

    def cast(self, ctx: CastContext) -> Any:
        """Attempt to call the target type as a constructor.

        Args:
            ctx (CastContext): Casting context.

        Returns:
            Any: Cast result.

        Raises:
            make_cast_value_error: When construction fails for the target type.
        """
        try:
            return ctx.target(ctx.value)
        except _CAST_STRATEGY_EXCEPTIONS as exc:
            target_name = getattr(ctx.target, '__name__', repr(ctx.target))
            raise make_cast_value_error(ctx.value, target_name) from exc


def _ensure_builtin_strategies() -> None:
    """Ensure builtin strategies."""
    global _BUILTIN_STRATEGIES_READY  # noqa: PLW0603 - module-level cache flag
    if _BUILTIN_STRATEGIES_READY:
        return
    _builtin_strategy_registry.reset(())
    _builtin_strategy_registry.register(_IdentityStrategy(), priority=60)
    _builtin_strategy_registry.register(_OptionalNoneStrategy(), priority=50)
    _builtin_strategy_registry.register(_UnionStrategy(), priority=40)
    _builtin_strategy_registry.register(_GenericStrategy(), priority=30)
    _builtin_strategy_registry.register(_ConverterStrategy(), priority=20)
    _builtin_strategy_registry.register(_FallbackStrategy(), priority=10)
    _BUILTIN_STRATEGIES_READY = True


# ============================================================================
# Module State
# ============================================================================

_BUILTIN_STRATEGIES_READY = False

_GENERIC_CONVERTERS: Final[Dict[type, Callable[[CastContext], Any]]] = {
    list: _cast_list_generic,
    dict: _cast_dict_generic,
    tuple: _cast_tuple_generic,
    set: _cast_set_generic,
    frozenset: _cast_frozenset_generic,
}

_custom_strategy_registry: StrategyRegistry[Any] = StrategyRegistry()
_builtin_strategy_registry: StrategyRegistry[Any] = StrategyRegistry()
