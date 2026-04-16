"""Attrs compatibility wrapper for data holders.

Responsibility: Stable attrs surface to keep slots policy consistent.
Usage: Use for project data classes instead of direct attrs imports.
Boundary: No dataclass or serialization policy.
"""

# ============================================================================
# Imports
# ============================================================================

import importlib
import typing
from functools import lru_cache
from typing import Any
from typing import Callable
from typing import Dict
from typing import cast
from typing import overload

attrs = cast(Any, importlib.import_module('attrs'))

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
_DecoratorT = typing.TypeVar('_DecoratorT', bound=Callable[..., Any])


if typing.TYPE_CHECKING:
    from typing_extensions import dataclass_transform
else:
    try:
        from typing_extensions import dataclass_transform as _runtime_dataclass_transform
    except ImportError:  # pragma: no cover - typing_extensions is required in compat envs

        def dataclass_transform(*args: Any, **kwargs: Any) -> Callable[[_DecoratorT], _DecoratorT]:
            """Provide a no-op fallback when typing_extensions is unavailable."""
            del args, kwargs

            def _identity(function: _DecoratorT) -> _DecoratorT:
                return function

            return _identity

    else:

        def dataclass_transform(*args: Any, **kwargs: Any) -> Callable[[_DecoratorT], _DecoratorT]:
            """Bridge older typing_extensions releases that lack field_specifiers."""
            try:
                return cast(
                    Callable[[_DecoratorT], _DecoratorT],
                    _runtime_dataclass_transform(*args, **kwargs),
                )
            except TypeError:

                def _identity(function: _DecoratorT) -> _DecoratorT:
                    return function

                return cast(
                    Callable[[_DecoratorT], _DecoratorT],
                    _runtime_dataclass_transform(),
                )


@overload
def define(cls: _ClassT, **kwargs: Any) -> _ClassT:
    """Decorate a class in place with attrs settings.

    Args:
        cls (_ClassT): Class to decorate.
        **kwargs (Any): Options forwarded to `attrs.define`.

    Returns:
        _ClassT: Decorated class.
    """


@overload
def define(**kwargs: Any) -> Callable[[_ClassT], _ClassT]:
    """Create a decorator that applies attrs settings later.

    Args:
        **kwargs (Any): Options forwarded to `attrs.define`.

    Returns:
        Callable[[_ClassT], _ClassT]: Decorator that configures the class.
    """


@dataclass_transform(field_specifiers=(field,))
def define(*args: Any, **kwargs: Any) -> Any:
    """Create an attrs class with a slots policy safe for generics.

    Args:
        *args (Any): Class or args for attrs.define.
        **kwargs (Any): attrs.define options.

    Returns:
        Any: Decorated class or decorator.

    Examples:
        >>> @define
        ... class Config:
        ...     value: int = field(default=0)
    """
    return _DEFINE(*args, **kwargs)


@overload
def frozen(cls: _ClassT, **kwargs: Any) -> _ClassT:
    """Decorate a class in place as an immutable attrs type.

    Args:
        cls (_ClassT): Class to decorate.
        **kwargs (Any): Options forwarded to `attrs.frozen`.

    Returns:
        _ClassT: Decorated class.
    """


@overload
def frozen(**kwargs: Any) -> Callable[[_ClassT], _ClassT]:
    """Create an immutable attrs decorator with deferred application.

    Args:
        **kwargs (Any): Options forwarded to `attrs.frozen`.

    Returns:
        Callable[[_ClassT], _ClassT]: Decorator that configures the class.
    """


@dataclass_transform(field_specifiers=(field,))
def frozen(*args: Any, **kwargs: Any) -> Any:
    """Create an immutable attrs class with a slots policy safe for generics.

    Args:
        *args (Any): Class or args for attrs.frozen.
        **kwargs (Any): attrs.frozen options.

    Returns:
        Any: Decorated class or decorator.

    Examples:
        >>> @frozen
        ... class Config:
        ...     value: int = field(default=0)
    """
    return _FROZEN(*args, **kwargs)


@overload
def mutable(cls: _ClassT, **kwargs: Any) -> _ClassT:
    """Decorate a class in place as a mutable attrs type.

    Args:
        cls (_ClassT): Class to decorate.
        **kwargs (Any): Options forwarded to `attrs.mutable`.

    Returns:
        _ClassT: Decorated class.
    """


@overload
def mutable(**kwargs: Any) -> Callable[[_ClassT], _ClassT]:
    """Create a mutable attrs decorator with deferred application.

    Args:
        **kwargs (Any): Options forwarded to `attrs.mutable`.

    Returns:
        Callable[[_ClassT], _ClassT]: Decorator that configures the class.
    """


@dataclass_transform(field_specifiers=(field,))
def mutable(*args: Any, **kwargs: Any) -> Any:
    """Create a mutable attrs class with a slots policy safe for generics.

    Args:
        *args (Any): Class or args for attrs.mutable.
        **kwargs (Any): attrs.mutable options.

    Returns:
        Any: Decorated class or decorator.

    Examples:
        >>> @mutable
        ... class Config:
        ...     value: int = field(default=0)
    """
    return _MUTABLE(*args, **kwargs)


def _dataclass_transform(*args: Any, **kwargs: Any) -> Any:
    """Preserve runtime access to the compatibility wrapper for tests and callers."""
    return dataclass_transform(*args, **kwargs)


def _build_attrs_dataclass_transform() -> Any:
    """Build a dataclass_transform decorator compatible with older typing_extensions."""
    try:
        return _dataclass_transform(field_specifiers=(field,))
    except TypeError:
        return _dataclass_transform()


# ============================================================================
# Private Helpers
# ============================================================================


def _is_generic_subclass(cls: object) -> bool:
    """Return whether cls is a Generic subclass.

    Args:
        cls (object): Input cls.

    Returns:
        bool: Computed result.
    """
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
    """Return whether generic slots are supported.

    Returns:
        bool: Computed result.
    """
    try:
        _T = typing.TypeVar('_T')

        @_attrs.define(slots=True)
        class _Probe(typing.Generic[_T]):
            value: int = 0

        return True
    except TypeError:
        return False


def _apply_slots_policy(cls: type, kwargs: Dict[str, Any]) -> Dict[str, Any]:
    """Apply slots policy.

    Args:
        cls (type): Input cls.
        kwargs (Dict[str, Any]): Keyword arguments.

    Returns:
        Dict[str, Any]: Computed result.
    """
    if 'slots' in kwargs:
        return kwargs
    if _is_generic_subclass(cls) and not _supports_generic_slots():
        updated = dict(kwargs)
        updated['slots'] = False
        return updated
    return kwargs


def _wrap_attrs_factory(factory: Callable[..., Any]) -> Callable[..., Any]:
    """Wrap attrs factory.

    Args:
        factory (Callable[..., Any]): Input factory.

    Returns:
        Callable[..., Any]: Computed result.
    """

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
