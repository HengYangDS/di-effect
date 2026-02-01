"""Compatibility patches and polyfills (Python 3.6+)."""

# ============================================================================
# Attrs compatibility (generic slots)
# ============================================================================

import typing
from functools import lru_cache

import attrs as _attrs

attrs = _attrs


def is_generic_subclass(cls):
    try:
        return issubclass(cls, typing.Generic)
    except TypeError:
        return typing.Generic in getattr(cls, '__mro__', ())


@lru_cache(maxsize=1)
def supports_generic_slots():
    try:
        _T = typing.TypeVar('_T')

        @attrs.define(slots=True)
        class _Probe(typing.Generic[_T]):
            value: int = 0

        return True
    except TypeError:
        return False


def apply_slots_policy(cls, kwargs):
    if 'slots' in kwargs:
        return kwargs
    if is_generic_subclass(cls) and not supports_generic_slots():
        updated = dict(kwargs)
        updated['slots'] = False
        return updated
    return kwargs


def wrap_attrs_factory(factory):
    def wrapper(*args, **kwargs):
        if args:
            cls = args[0]
            if isinstance(cls, type):
                return factory(cls, **apply_slots_policy(cls, kwargs))
            return factory(*args, **kwargs)

        def decorator(cls):
            return factory(cls, **apply_slots_policy(cls, kwargs))

        return decorator

    return wrapper


define = wrap_attrs_factory(_attrs.define)
mutable = wrap_attrs_factory(_attrs.mutable)
frozen = wrap_attrs_factory(_attrs.frozen)
field = _attrs.field
evolve = _attrs.evolve
asdict = _attrs.asdict
has = _attrs.has

ATTRS_SLOTS = True

# ============================================================================
# Cache compatibility
# ============================================================================

try:
    from functools import cache
except ImportError:
    from functools import lru_cache as _lru_cache

    def cache(user_function):  # type: ignore[override]
        """Fallback cache decorator for Python <3.9."""
        return _lru_cache(maxsize=None)(user_function)

try:
    from functools import cached_property
except ImportError:
    from backports.cached_property import cached_property

# ============================================================================
# Contextlib compatibility
# ============================================================================

from typing import Generator
from typing import Optional
from typing import TypeVar

try:
    from contextlib import asynccontextmanager
    from contextlib import nullcontext
except ImportError:
    from contextlib import contextmanager

    from async_generator import asynccontextmanager

    _T = TypeVar('_T')

    @contextmanager
    def nullcontext(enter_result: Optional[_T] = None) -> Generator[Optional[_T], None, None]:
        """No-op context manager for Python 3.6 (available in 3.7+)."""
        yield enter_result

# ============================================================================
# Dispatch compatibility
# ============================================================================

try:
    from functools import singledispatchmethod
except ImportError:
    from singledispatchmethod import singledispatchmethod

# ============================================================================
# importlib.resources compatibility
# ============================================================================

try:
    from importlib import resources
    from importlib.resources import files
except (ImportError, AttributeError):
    import importlib_resources as resources
    from importlib_resources import files

# ============================================================================
# tomllib compatibility
# ============================================================================

try:
    import tomllib
except ImportError:
    import tomli as tomllib

# ============================================================================
# zoneinfo compatibility
# ============================================================================

try:
    from zoneinfo import ZoneInfo
    from zoneinfo import available_timezones
except ImportError:
    from backports.zoneinfo import ZoneInfo
    from backports.zoneinfo import available_timezones


__all__ = [
    'ATTRS_SLOTS',
    'apply_slots_policy',
    'asdict',
    'define',
    'evolve',
    'field',
    'frozen',
    'has',
    'is_generic_subclass',
    'mutable',
    'supports_generic_slots',
    'wrap_attrs_factory',
    'cache',
    'cached_property',
    'asynccontextmanager',
    'nullcontext',
    'singledispatchmethod',
    'resources',
    'files',
    'tomllib',
    'ZoneInfo',
    'available_timezones',
]
