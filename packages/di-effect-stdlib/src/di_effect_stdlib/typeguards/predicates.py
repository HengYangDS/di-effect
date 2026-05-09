"""Shared predicate helpers for type guard modules.

Responsibility: Provide reusable low-level predicates for type and value inspection.
Usage: Import from type guard helpers that need shared predicate semantics.
Boundary: No casting or error construction.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Union

# ============================================================================
# Public API
# ============================================================================


def is_non_bool_instance(obj: object, types: Union[type, tuple]) -> bool:
    """Return whether ``obj`` is an instance of ``types`` excluding bool."""
    return isinstance(obj, types) and not isinstance(obj, bool)


def is_none_type(obj: type) -> bool:
    """Return whether ``obj`` is ``NoneType``."""
    return obj is type(None)


def is_any_type(obj: type) -> bool:
    """Return whether ``obj`` is ``typing.Any``."""
    from typing import Any as TypingAny

    return obj is TypingAny
