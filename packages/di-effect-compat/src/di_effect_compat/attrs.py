"""Attrs compatibility wrappers with Generic+slots guard (Python 3.6-3.13)."""

# ============================================================================
# Imports
# ============================================================================

import typing
from functools import lru_cache

import attrs as _attrs

__all__ = [
    'apply_slots_policy',
    'asdict',
    'attrs',
    'define',
    'evolve',
    'field',
    'frozen',
    'has',
    'is_generic_subclass',
    'mutable',
    'supports_generic_slots',
    'wrap_attrs_factory',
]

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
