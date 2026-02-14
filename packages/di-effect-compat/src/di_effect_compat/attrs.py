"""attrs compatibility wrappers with a Generic+slots guard to avoid old-Python
generic+slots errors (Python 3.6+).

Usage:
    from di_effect_compat.attrs import define
    from di_effect_compat.attrs import field

Example:
    >>> @define
    ... class Config:
    ...     value: int = field(default=0)
"""

# ============================================================================
# Imports
# ============================================================================

import typing
from functools import lru_cache
from typing import Any
from typing import Callable
from typing import Dict

import attrs as _attrs

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'define',
    'frozen',
    'mutable',
    'field',
    'evolve',
    'asdict',
    'has',
]


# ============================================================================
# Public API
# ============================================================================

field = _attrs.field
evolve = _attrs.evolve
asdict = _attrs.asdict
has = _attrs.has


def define(*args: Any, **kwargs: Any) -> Any:
    """Create an attrs class with the generic slots policy applied.

    Args:
        *args: Class or args for attrs.define.
        **kwargs: attrs.define options.
    Returns:
        Decorated class or decorator.
    Example:
        >>> @define
        ... class Config:
        ...     value: int = field(default=0)
    """
    return _DEFINE(*args, **kwargs)


def frozen(*args: Any, **kwargs: Any) -> Any:
    """Create an immutable attrs class with the generic slots policy applied.

    Args:
        *args: Class or args for attrs.frozen.
        **kwargs: attrs.frozen options.
    Returns:
        Decorated class or decorator.
    Example:
        >>> @frozen
        ... class Config:
        ...     value: int = field(default=0)
    """
    return _FROZEN(*args, **kwargs)


def mutable(*args: Any, **kwargs: Any) -> Any:
    """Create a mutable attrs class with the generic slots policy applied.

    Args:
        *args: Class or args for attrs.mutable.
        **kwargs: attrs.mutable options.
    Returns:
        Decorated class or decorator.
    Example:
        >>> @mutable
        ... class Config:
        ...     value: int = field(default=0)
    """
    return _MUTABLE(*args, **kwargs)


# ============================================================================
# Private Helpers
# ============================================================================


def _is_generic_subclass(cls: object) -> bool:
    if not isinstance(cls, type):
        return False
    generic_base = getattr(typing, 'Generic', None)
    try:
        if isinstance(generic_base, type):
            return issubclass(cls, generic_base)
        return False
    except TypeError:
        return typing.Generic in getattr(cls, '__mro__', ())


@lru_cache(maxsize=1)
def _supports_generic_slots() -> bool:
    try:
        _T = typing.TypeVar('_T')

        @_attrs.define(slots=True)
        class _Probe(typing.Generic[_T]):
            value: int = 0

        return True
    except TypeError:
        return False


def _apply_slots_policy(cls: type, kwargs: Dict[str, Any]) -> Dict[str, Any]:
    if 'slots' in kwargs:
        return kwargs
    if _is_generic_subclass(cls) and not _supports_generic_slots():
        updated = dict(kwargs)
        updated['slots'] = False
        return updated
    return kwargs


def _wrap_attrs_factory(factory: Callable[..., Any]) -> Callable[..., Any]:
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        if args:
            cls = args[0]
            if isinstance(cls, type):
                return factory(cls, **_apply_slots_policy(cls, kwargs))
            return factory(*args, **kwargs)

        def decorator(cls: type) -> Any:
            return factory(cls, **_apply_slots_policy(cls, kwargs))

        return decorator

    return wrapper


# ============================================================================
# Module State
# ============================================================================

_DEFINE = _wrap_attrs_factory(_attrs.define)
_FROZEN = _wrap_attrs_factory(_attrs.frozen)
_MUTABLE = _wrap_attrs_factory(_attrs.mutable)
