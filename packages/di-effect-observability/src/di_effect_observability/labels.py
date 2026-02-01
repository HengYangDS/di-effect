"""Shared label helpers for observability plugins."""

from typing import Any

from di_effect_core.keys import key_display

__all__ = [
    'comp_label',
    'dep_label',
]


def dep_label(dep_key: Any) -> str:
    """Return a stable label for dependency keys with safe fallback."""
    try:
        return key_display(dep_key)
    except TypeError:
        return str(dep_key)


def comp_label(computation: Any) -> str:
    """Return a stable label for computations (prefer wrapped _fn name)."""
    fn = getattr(computation, '_fn', computation)
    return getattr(fn, '__name__', str(fn))
