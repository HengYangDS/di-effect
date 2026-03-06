"""Attrs compatibility wrapper for data holders.

Responsibility: Stable attrs surface to keep slots policy consistent.
Usage: Use for project data classes instead of direct attrs imports.
Boundary: No dataclass or serialization policy.
"""

# ============================================================================
# Imports
# ============================================================================

import typing
from functools import lru_cache
from typing import Any
from typing import Callable
from typing import Dict
from typing import overload

import attrs
from typing_extensions import dataclass_transform

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'field',
    'evolve',
    'asdict',
    'has',
    'define',
    'frozen',
    'mutable',
]

# ============================================================================
# Public API
# ============================================================================

field = attrs.field
evolve = attrs.evolve
asdict = attrs.asdict
has = attrs.has

_ClassT = typing.TypeVar('_ClassT', bound=type)


@overload
def define(cls: _ClassT, **kwargs: Any) -> _ClassT: ...


@overload
def define(**kwargs: Any) -> Callable[[_ClassT], _ClassT]: ...


@dataclass_transform(field_specifiers=(field,))
def define(*args: Any, **kwargs: Any) -> Any:
    """Create an attrs class with a slots policy safe for generics.

    Args:
        *args: Class or args for attrs.define.
        **kwargs: attrs.define options.

    Returns:
        Decorated class or decorator.

    Examples:
        >>> @define
        ... class Config:
        ...     value: int = field(default=0)
    """
    return _DEFINE(*args, **kwargs)


@overload
def frozen(cls: _ClassT, **kwargs: Any) -> _ClassT: ...


@overload
def frozen(**kwargs: Any) -> Callable[[_ClassT], _ClassT]: ...


@dataclass_transform(field_specifiers=(field,))
def frozen(*args: Any, **kwargs: Any) -> Any:
    """Create an immutable attrs class with a slots policy safe for generics.

    Args:
        *args: Class or args for attrs.frozen.
        **kwargs: attrs.frozen options.

    Returns:
        Decorated class or decorator.

    Examples:
        >>> @frozen
        ... class Config:
        ...     value: int = field(default=0)
    """
    return _FROZEN(*args, **kwargs)


@overload
def mutable(cls: _ClassT, **kwargs: Any) -> _ClassT: ...


@overload
def mutable(**kwargs: Any) -> Callable[[_ClassT], _ClassT]: ...


@dataclass_transform(field_specifiers=(field,))
def mutable(*args: Any, **kwargs: Any) -> Any:
    """Create a mutable attrs class with a slots policy safe for generics.

    Args:
        *args: Class or args for attrs.mutable.
        **kwargs: attrs.mutable options.

    Returns:
        Decorated class or decorator.

    Examples:
        >>> @mutable
        ... class Config:
        ...     value: int = field(default=0)
    """
    return _MUTABLE(*args, **kwargs)


# ============================================================================
# Private Helpers
# ============================================================================


def _is_generic_subclass(cls: object) -> bool:
    """Return whether cls is a Generic subclass."""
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
    """Return whether generic slots are supported."""
    try:
        _T = typing.TypeVar('_T')

        @_attrs.define(slots=True)
        class _Probe(typing.Generic[_T]):
            value: int = 0

        return True
    except TypeError:
        return False


def _apply_slots_policy(cls: type, kwargs: Dict[str, Any]) -> Dict[str, Any]:
    """Apply slots policy."""
    if 'slots' in kwargs:
        return kwargs
    if _is_generic_subclass(cls) and not _supports_generic_slots():
        updated = dict(kwargs)
        updated['slots'] = False
        return updated
    return kwargs


def _wrap_attrs_factory(factory: Callable[..., Any]) -> Callable[..., Any]:
    """Wrap attrs factory."""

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


class _AttrsFacade:
    """Facade for patchable attrs factories."""

    def __init__(self) -> None:
        self.define = attrs.define
        self.frozen = attrs.frozen
        self.mutable = attrs.mutable


_attrs = _AttrsFacade()
_DEFINE = _wrap_attrs_factory(_attrs.define)
_FROZEN = _wrap_attrs_factory(_attrs.frozen)
_MUTABLE = _wrap_attrs_factory(_attrs.mutable)
