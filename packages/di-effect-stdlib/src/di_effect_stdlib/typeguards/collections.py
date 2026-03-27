"""Collection type guard helpers.

Responsibility: Provide collection-focused type guards so call sites stay consistent.
Usage: Use when validating mapping/iterable inputs.
Boundary: No parsing or conversion.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable
from collections.abc import Mapping
from typing import Any
from typing import Iterable as TypingIterable
from typing import Mapping as TypingMapping

from typing_extensions import TypeGuard

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'is_mapping',
    'is_iterable_not_string',
]

# ============================================================================
# Public API
# ============================================================================


def is_mapping(obj: Any) -> TypeGuard[TypingMapping[Any, Any]]:
    """Return True when object is a Mapping.

    Args:
        obj (Any): Object to inspect.

    Returns:
        TypeGuard[TypingMapping[Any, Any]]: True when obj implements Mapping.
    """
    return isinstance(obj, Mapping)


def is_iterable_not_string(obj: Any) -> TypeGuard[TypingIterable[Any]]:
    """Return True when object is iterable and not str/bytes.

    Args:
        obj (Any): Object to inspect.

    Returns:
        TypeGuard[TypingIterable[Any]]: True when obj is iterable and not a string/bytes.
    """
    return isinstance(obj, Iterable) and not isinstance(obj, (str, bytes))
