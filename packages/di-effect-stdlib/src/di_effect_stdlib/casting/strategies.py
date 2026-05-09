"""Casting strategy helpers for conversion policies.

Responsibility: Define strategies for casting behavior so behavior stays consistent.
Usage: Use when selecting conversion strategies.
Boundary: No external adapters.
"""

# ============================================================================
# Imports
# ============================================================================

import datetime
from typing import Callable
from typing import Dict
from typing import Iterable
from typing import List
from typing import Tuple
from typing import Union
from typing import cast as typing_cast

from typing_extensions import Final
from typing_extensions import Protocol

from di_effect_compat.runtime.attrs import frozen
from di_effect_core.policy.strategies import StrategyRegistry
from di_effect_stdlib.casting.converters import _TYPE_CONVERTERS
from di_effect_stdlib.casting.converters import build_collection
from di_effect_stdlib.casting.converters import to_dict_value
from di_effect_stdlib.casting.converters import to_list_value
from di_effect_stdlib.constants.groups import DICT_TYPE_ARGS
from di_effect_stdlib.typeguards.errors import make_cast_value_error
from di_effect_stdlib.typeguards.errors import make_union_cast_error
from di_effect_stdlib.typeguards.lists import filter_none_types
from di_effect_stdlib.typeguards.typing import has_type_args

# ============================================================================
# Types and Constants
# ============================================================================

_NestedCaster = Callable[[object, object, str, int, Dict[str, object]], object]
_CAST_STRATEGY_EXCEPTIONS = (TypeError, ValueError)
_BUILTIN_STRATEGIES_READY = False

# ============================================================================
# Public API
# ============================================================================


@frozen
class CastContext:
    """Precomputed context for strategy dispatch."""

    value: object
    target: type
    origin: object
    args: Tuple[object, ...]
    delim: str
    depth: int
    opts: Dict[str, object]
    caster: _NestedCaster


class CastStrategyBase:
    """Base class for cast strategies with auto-registration.

    Subclasses are automatically registered unless register=False is specified.
    This eliminates boilerplate and follows the pattern used by Django models
    and Flask blueprints.

    """

    __slots__ = ()

    def __init_subclass__(cls, register: bool = True, priority: int = 0, **kwargs: object) -> None:
        """Auto-register subclasses as cast strategies (PEP 487)."""
        super().__init_subclass__(**kwargs)
        if register:
            register_cast_strategy(cls(), priority=priority)

    def can_cast(self, value: object, target: type) -> bool:
        """Check if this strategy can convert value to target type."""
        raise NotImplementedError(f'{type(self).__name__} must implement can_cast()')

    def cast(self, value: object, target: type) -> object:
        """Convert value to target type."""
        raise NotImplementedError(f'{type(self).__name__} must implement cast()')


def register_cast_strategy(strategy: object, *, priority: int = 0) -> None:
    """Register a custom cast strategy (Open/Closed Principle).

    Allows extending cast() with custom type conversions without modifying
    core code. Strategies are tried by priority, then reverse registration order.

    Related: implement can_cast/cast or subclass CastStrategyBase.
    """
    CUSTOM_STRATEGY_REGISTRY.register(
        typing_cast(_CustomCastStrategy, strategy),
        priority=priority,
    )


def list_cast_strategies() -> List[object]:
    """Return registered strategies in execution order (priority + LIFO)."""
    return typing_cast(List[object], CUSTOM_STRATEGY_REGISTRY.snapshot())


def reset_cast_strategies(strategies: Iterable[object] = ()) -> None:
    """Reset registry to the provided strategies."""
    CUSTOM_STRATEGY_REGISTRY.reset(typing_cast(Iterable[_CustomCastStrategy], strategies))


def ensure_builtin_strategies() -> None:
    """Ensure builtin strategies."""
    global _BUILTIN_STRATEGIES_READY  # noqa: PLW0603
    if _BUILTIN_STRATEGIES_READY:
        return
    BUILTIN_STRATEGY_REGISTRY.reset(())
    BUILTIN_STRATEGY_REGISTRY.register(_IdentityStrategy(), priority=60)
    BUILTIN_STRATEGY_REGISTRY.register(_OptionalNoneStrategy(), priority=50)
    BUILTIN_STRATEGY_REGISTRY.register(_UnionStrategy(), priority=40)
    BUILTIN_STRATEGY_REGISTRY.register(_GenericStrategy(), priority=30)
    BUILTIN_STRATEGY_REGISTRY.register(_ConverterStrategy(), priority=20)
    BUILTIN_STRATEGY_REGISTRY.register(_FallbackStrategy(), priority=10)
    _BUILTIN_STRATEGIES_READY = True


# ============================================================================
# Private Helpers
# ============================================================================


class _CustomCastStrategy(Protocol):
    """Protocol for extension strategies registered by callers."""

    def can_cast(self, value: object, target: type) -> bool:
        """Return whether this strategy can cast the value to target."""
        ...

    def cast(self, value: object, target: type) -> object:
        """Cast one value to target."""
        ...


class _ContextCastStrategy(Protocol):
    """Protocol for built-in strategies operating on precomputed cast context."""

    def can_cast(self, ctx: 'CastContext') -> bool:
        """Return whether this strategy can handle the context."""
        ...

    def cast(self, ctx: 'CastContext') -> object:
        """Cast one context."""
        ...


def _try_identity_cast(value: object, target: type) -> Tuple[bool, object]:
    """Try identity cast (value already matches type)."""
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


def _cast_union(ctx: CastContext) -> object:
    """Cast union."""
    non_none = filter_none_types(ctx.args)

    if len(non_none) == 1:
        return ctx.caster(
            ctx.value,
            _require_cast_target(non_none[0], label='Union argument'),
            ctx.delim,
            ctx.depth,
            ctx.opts,
        )

    errors = []
    for typ in non_none:
        target_type = _require_cast_target(typ, label='Union argument')
        try:
            return ctx.caster(ctx.value, target_type, ctx.delim, ctx.depth, ctx.opts)
        except _CAST_STRATEGY_EXCEPTIONS as exc:
            type_name = getattr(target_type, '__name__', repr(target_type))
            errors.append(f'{type_name}: {exc}')

    raise make_union_cast_error(ctx.value, errors)


def _cast_collection_items(
    ctx: CastContext,
    items: List[object],
    target_type: object,
) -> List[object]:
    """Cast collection items."""
    return [ctx.caster(item, target_type, ctx.delim, ctx.depth, ctx.opts) for item in items]


def _cast_collection_generic(
    ctx: CastContext,
    factory: Callable[[Iterable[object]], object],
) -> object:
    """Cast collection generic."""
    items = to_list_value(ctx.value, ctx.delim)
    if has_type_args(ctx.args):
        items = _cast_collection_items(
            ctx,
            items,
            _require_cast_target(ctx.args[0], label='collection item type'),
        )
    return build_collection(factory, items)


def _cast_list_generic(ctx: CastContext) -> List[object]:
    """Cast list generic."""
    return typing_cast(List[object], _cast_collection_generic(ctx, list))


def _cast_dict_generic(ctx: CastContext) -> Dict[object, object]:
    """Cast dict generic."""
    result = to_dict_value(ctx.value)
    if ctx.args and len(ctx.args) == DICT_TYPE_ARGS:
        key_type = _require_cast_target(ctx.args[0], label='dict key type')
        value_type = _require_cast_target(ctx.args[1], label='dict value type')
        return {
            ctx.caster(k, key_type, ctx.delim, ctx.depth, ctx.opts): ctx.caster(
                v, value_type, ctx.delim, ctx.depth, ctx.opts
            )
            for k, v in result.items()
        }
    return result


def _cast_tuple_generic(ctx: CastContext) -> Tuple[object, ...]:
    """Cast tuple generic."""
    if ctx.args and len(ctx.args) > 1 and ctx.args[1] is not Ellipsis:
        raise TypeError('Heterogeneous tuples are not supported; use Tuple[T, ...]')
    return typing_cast(
        Tuple[object, ...],
        _cast_collection_generic(ctx, tuple),
    )


def _cast_set_generic(ctx: CastContext) -> set:
    """Cast set generic."""
    return typing_cast(set, _cast_collection_generic(ctx, set))


def _cast_frozenset_generic(ctx: CastContext) -> frozenset:
    """Cast frozenset generic."""
    return typing_cast(frozenset, _cast_collection_generic(ctx, frozenset))


def _cast_generic(ctx: CastContext) -> object:
    """Cast generic."""
    converter = None if not isinstance(ctx.origin, type) else _GENERIC_CONVERTERS.get(ctx.origin)
    if converter:
        return converter(ctx)
    raise TypeError(f'Unsupported generic: {ctx.origin}')


def _require_cast_target(value: object, *, label: str) -> object:
    """Return a nested cast target, including supported generic aliases."""
    if isinstance(value, type) or getattr(value, '__origin__', None) is not None:
        return value
    raise TypeError(f'{label} must be a type or generic alias, got {value!r}')


class _IdentityStrategy:
    def can_cast(self, ctx: CastContext) -> bool:
        """Return True when value already matches the target type."""
        if ctx.origin is not None:
            return False
        success, _ = _try_identity_cast(ctx.value, ctx.target)
        return success

    def cast(self, ctx: CastContext) -> object:
        """Return the input value unchanged when it matches the target."""
        _success, result = _try_identity_cast(ctx.value, ctx.target)
        return result


class _OptionalNoneStrategy:
    def can_cast(self, ctx: CastContext) -> bool:
        """Return True when target allows None and value is None."""
        return ctx.value is None and ctx.origin is Union and type(None) in ctx.args

    def cast(self, ctx: CastContext) -> object:
        """Return None for optional targets."""
        _ = ctx
        return None


class _UnionStrategy:
    def can_cast(self, ctx: CastContext) -> bool:
        """Return True when target is a Union."""
        return ctx.origin is Union

    def cast(self, ctx: CastContext) -> object:
        """Attempt union casts until one succeeds."""
        return _cast_union(ctx)


class _GenericStrategy:
    def can_cast(self, ctx: CastContext) -> bool:
        """Return True when target is a supported generic."""
        return ctx.origin is not None and ctx.origin is not Union

    def cast(self, ctx: CastContext) -> object:
        """Cast generic collections using registered converters."""
        return _cast_generic(ctx)


class _ConverterStrategy:
    def can_cast(self, ctx: CastContext) -> bool:
        """Return True when a converter exists for the target type."""
        return ctx.target in _TYPE_CONVERTERS

    def cast(self, ctx: CastContext) -> object:
        """Convert value using a registered converter."""
        converter = _TYPE_CONVERTERS[ctx.target]
        return converter(ctx.value, delim=ctx.delim, opts=ctx.opts)


class _FallbackStrategy:
    def can_cast(self, ctx: CastContext) -> bool:
        """Always return True as a fallback strategy."""
        _ = ctx
        return True

    def cast(self, ctx: CastContext) -> object:
        """Attempt to call the target type as a constructor."""
        try:
            return ctx.target(ctx.value)
        except _CAST_STRATEGY_EXCEPTIONS as exc:
            target_name = getattr(ctx.target, '__name__', repr(ctx.target))
            raise make_cast_value_error(ctx.value, target_name) from exc


# ============================================================================
# Module State
# ============================================================================

CUSTOM_STRATEGY_REGISTRY: StrategyRegistry[_CustomCastStrategy] = StrategyRegistry()
BUILTIN_STRATEGY_REGISTRY: StrategyRegistry[_ContextCastStrategy] = StrategyRegistry()
_GENERIC_CONVERTERS: Final[Dict[type, Callable[[CastContext], object]]] = {
    list: _cast_list_generic,
    dict: _cast_dict_generic,
    tuple: _cast_tuple_generic,
    set: _cast_set_generic,
    frozenset: _cast_frozenset_generic,
}
