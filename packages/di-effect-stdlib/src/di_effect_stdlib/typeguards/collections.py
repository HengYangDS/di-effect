"""Collection type guard helpers.

Responsibility: Provide collection-focused type guards so call sites stay consistent.
Usage: Use when validating mapping/iterable inputs.
Boundary: No parsing or conversion.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable
from collections.abc import Iterable as TypingIterable
from collections.abc import Mapping
from collections.abc import Mapping as TypingMapping
from typing import TypeGuard

# ============================================================================
# Public API
# ============================================================================


def is_mapping(obj: object) -> TypeGuard[TypingMapping[object, object]]:
    """Return True when object is a Mapping."""
    return isinstance(obj, Mapping)


def is_iterable_not_string(obj: object) -> TypeGuard[TypingIterable[object]]:
    """Return True when object is iterable and not str/bytes."""
    return isinstance(obj, Iterable) and not isinstance(obj, (str, bytes))
