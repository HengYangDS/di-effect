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
from typing import Callable
from typing import Dict
from typing import cast

import typing_extensions
from typing_extensions import Protocol

import di_effect_compat.runtime.dataclass_transform_compat as dataclass_transform_compat

# ============================================================================
# Types and Constants
# ============================================================================

_ClassT = typing.TypeVar('_ClassT', bound=type)
_FieldT = typing.TypeVar('_FieldT')
DATACLASS_TRANSFORM_FIELD_SPECIFIERS_READY = dataclass_transform_compat.FIELD_SPECIFIERS_READY

# ============================================================================
# Public API
# ============================================================================


@typing.overload
def field(default: _FieldT, **kwargs: object) -> _FieldT:
    """Return one typed attrs field definition with a positional default."""


@typing.overload
def field(*, default: _FieldT, **kwargs: object) -> _FieldT:
    """Return one typed attrs field definition with a keyword default."""


@typing.overload
def field(*, factory: Callable[[], _FieldT], **kwargs: object) -> _FieldT:
    """Return one typed attrs field definition with a factory."""


@typing.overload
def field(*args: object, **kwargs: object) -> _FieldT:
    """Return one typed attrs field definition inferred from assignment context."""


def field(*args: object, **kwargs: object) -> object:
    """Return one attrs field definition using the canonical attrs backend."""
    return _attrs_module.field(*args, **kwargs)


def evolve(*args: object, **kwargs: object) -> object:
    """Return one attrs-evolved instance using the canonical attrs backend."""
    return _attrs_module.evolve(*args, **kwargs)


def asdict(*args: object, **kwargs: object) -> object:
    """Return one attrs instance serialized with the canonical attrs backend."""
    return _attrs_module.asdict(*args, **kwargs)


def has(*args: object, **kwargs: object) -> object:
    """Return whether one object is an attrs class via the canonical attrs backend."""
    return _attrs_module.has(*args, **kwargs)


@typing.overload
def define(cls: _ClassT, **kwargs: object) -> _ClassT:
    """Decorate one class with attrs.define."""


@typing.overload
def define(**kwargs: object) -> Callable[[_ClassT], _ClassT]:
    """Return an attrs.define decorator."""


@typing_extensions.dataclass_transform(field_specifiers=(field,))
def define(*args: object, **kwargs: object) -> object:
    """Create an attrs class with a slots policy safe for generics."""
    return _DEFINE(*args, **kwargs)


@typing.overload
def frozen(cls: _ClassT, **kwargs: object) -> _ClassT:
    """Decorate one class with attrs.frozen."""


@typing.overload
def frozen(**kwargs: object) -> Callable[[_ClassT], _ClassT]:
    """Return an attrs.frozen decorator."""


@typing_extensions.dataclass_transform(field_specifiers=(field,))
def frozen(*args: object, **kwargs: object) -> object:
    """Create an immutable attrs class with a slots policy safe for generics."""
    return _FROZEN(*args, **kwargs)


@typing.overload
def mutable(cls: _ClassT, **kwargs: object) -> _ClassT:
    """Decorate one class with attrs.mutable."""


@typing.overload
def mutable(**kwargs: object) -> Callable[[_ClassT], _ClassT]:
    """Return an attrs.mutable decorator."""


@typing_extensions.dataclass_transform(field_specifiers=(field,))
def mutable(*args: object, **kwargs: object) -> object:
    """Create a mutable attrs class with a slots policy safe for generics."""
    return _MUTABLE(*args, **kwargs)


# ============================================================================
# Private Helpers
# ============================================================================


class _AttrsModule(Protocol):
    def field(self, *args: object, **kwargs: object) -> object:
        """Return one attrs field definition."""
        ...

    def define(self, *args: object, **kwargs: object) -> object:
        """Create an attrs-defined class or decorator."""
        ...

    def frozen(self, *args: object, **kwargs: object) -> object:
        """Create an attrs-frozen class or decorator."""
        ...

    def mutable(self, *args: object, **kwargs: object) -> object:
        """Create an attrs-mutable class or decorator."""
        ...

    def evolve(self, *args: object, **kwargs: object) -> object:
        """Return one attrs-evolved instance."""
        ...

    def asdict(self, *args: object, **kwargs: object) -> object:
        """Return one attrs instance serialized as a dict."""
        ...

    def has(self, *args: object, **kwargs: object) -> object:
        """Return whether one object is an attrs class."""
        ...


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
        define_with_slots = cast(Callable[[type], type], _attrs.define(slots=True))

        @define_with_slots
        class _Probe(typing.Generic[_T]):
            value: int = 0

        return True
    except TypeError:
        return False


def _apply_slots_policy(cls: type, kwargs: Dict[str, object]) -> Dict[str, object]:
    """Apply slots policy."""
    if 'slots' in kwargs:
        return kwargs
    if _is_generic_subclass(cls) and not _supports_generic_slots():
        updated = dict(kwargs)
        updated['slots'] = False
        return updated
    return kwargs


def _wrap_attrs_factory(factory: Callable[..., object]) -> Callable[..., object]:
    """Wrap attrs factory."""

    def wrapper(*args: object, **kwargs: object) -> object:
        if args:
            cls = args[0]
            if isinstance(cls, type):
                return factory(cls, **_apply_slots_policy(cls, kwargs))
            return factory(*args, **kwargs)

        def decorator(cls: type) -> object:
            return factory(cls, **_apply_slots_policy(cls, kwargs))

        return decorator

    return wrapper


class _AttrsFacade:
    """Facade for patchable attrs factories."""

    define: Callable[..., object]
    frozen: Callable[..., object]
    mutable: Callable[..., object]

    def __init__(self) -> None:
        self.define = _attrs_module.define
        self.frozen = _attrs_module.frozen
        self.mutable = _attrs_module.mutable


# ============================================================================
# Module State
# ============================================================================

_attrs_module = cast(_AttrsModule, importlib.import_module('attrs'))
_attrs: _AttrsFacade = _AttrsFacade()
_DEFINE = _wrap_attrs_factory(_attrs.define)
_FROZEN = _wrap_attrs_factory(_attrs.frozen)
_MUTABLE = _wrap_attrs_factory(_attrs.mutable)
