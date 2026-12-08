"""Cached type-hint inspection.

Responsibility: Provide cached type-hint inspection helpers so reuse stays efficient.
Usage: Use internally for typing analysis.
Boundary: No dependency resolution.
"""

# ============================================================================
# Imports
# ============================================================================

from annotationlib import Format
from annotationlib import ForwardRef
from collections.abc import Callable
from functools import cache
from typing import Any
from typing import ClassVar
from typing import get_args
from typing import get_origin
from typing import get_type_hints

# ============================================================================
# Types and Constants
# ============================================================================

PRIMITIVE_TYPES: tuple[type, ...] = (int, str, float, bool, type(None))

# ============================================================================
# Public API
# ============================================================================


def get_type_hints_cached(target: Callable[..., Any]) -> dict[str, Any]:
    """Return the type hints of a callable or a class, as `typing.get_type_hints` reads them.

    A hint that names a type that cannot be resolved, such as one imported only for type checking,
    is one forward reference for the whole annotation, so its parameter reads as unmarked; every
    other hint keeps its value. Only a read in which every name resolves is cached, so a name that
    is defined later resolves on a later read.
    """
    try:
        return _resolved_type_hints(target)
    except NameError:
        return _type_hints_with_unresolved_names(target)


# ============================================================================
# Private Helpers
# ============================================================================


@cache
def _resolved_type_hints(target: Callable[..., Any]) -> dict[str, Any]:
    """Return the hints of *target* when every name in them resolves, and cache them."""
    return get_type_hints(target)


def _type_hints_with_unresolved_names(target: Callable[..., Any]) -> dict[str, Any]:
    """Return the hints of *target*, each one that names an unresolvable type as a forward ref.

    A `ClassVar` keeps its form, so that a class attribute is still recognised as one.
    """
    hints = get_type_hints(target, format=Format.FORWARDREF)
    sources = get_type_hints(target, format=Format.STRING)
    return {
        name: ForwardRef(sources[name])
        if get_origin(hint) is not ClassVar and _has_forward_ref(hint)
        else hint
        for name, hint in hints.items()
    }


def _has_forward_ref(hint: object) -> bool:
    """Return whether *hint* is a forward reference or has one among its arguments.

    The arguments include a `Callable`'s parameter list, which is a list.
    """
    if isinstance(hint, ForwardRef):
        return True
    arguments = hint if isinstance(hint, list | tuple) else get_args(hint)
    return any(_has_forward_ref(argument) for argument in arguments)
