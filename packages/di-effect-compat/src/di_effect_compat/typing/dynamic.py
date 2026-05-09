"""Dynamic boundary typing helpers.

Responsibility: Represent values intentionally crossing dynamic plugin or CLI boundaries.
Usage: Use at adapter, optional-dependency, and runtime-namespace edges before narrowing.
Boundary: No runtime validation or coercion.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import TYPE_CHECKING
from typing import Iterator
from typing import Tuple
from typing import cast

from typing_extensions import Protocol

# ============================================================================
# Type Checking
# ============================================================================

if TYPE_CHECKING:
    from typing import Any as DynamicValue
else:

    class DynamicValue(Protocol):
        """Protocol for values whose concrete shape is supplied by a runtime boundary."""

        def __getattr__(self, name: str) -> 'DynamicValue':
            """Return a nested dynamic attribute."""
            ...

        def __call__(self, *args: object, **kwargs: object) -> 'DynamicValue':
            """Call a dynamic callable value."""
            ...

        def __getitem__(self, key: object) -> 'DynamicValue':
            """Return a dynamic item by key."""
            ...

        def __setitem__(self, key: object, value: object) -> None:
            """Assign one dynamic item by key."""
            ...

        def __iter__(self) -> Iterator['DynamicValue']:
            """Iterate dynamic values."""
            ...

        def __await__(self) -> Iterator[object]:
            """Await a dynamic value."""
            ...

        def __enter__(self) -> 'DynamicValue':
            """Enter a dynamic context manager."""
            ...

        def __exit__(self, *exc: object) -> object:
            """Exit a dynamic context manager."""
            ...

        def __bool__(self) -> bool:
            """Return dynamic truthiness."""
            ...

        def __int__(self) -> int:
            """Return a dynamic integer coercion."""
            ...

        def __float__(self) -> float:
            """Return a dynamic float coercion."""
            ...

        def __str__(self) -> str:
            """Return a dynamic string coercion."""
            ...

        def get(self, key: object, default: object = None) -> 'DynamicValue':
            """Return one dynamic mapping value."""
            ...

        def keys(self) -> Iterator['DynamicValue']:
            """Return dynamic mapping keys."""
            ...

        def values(self) -> Iterator['DynamicValue']:
            """Return dynamic mapping values."""
            ...

        def items(self) -> Iterator[Tuple['DynamicValue', 'DynamicValue']]:
            """Return dynamic mapping items."""
            ...

# ============================================================================
# Public API
# ============================================================================


def as_dynamic(value: object) -> DynamicValue:
    """Type-cast one runtime value at a dynamic boundary."""
    return cast(DynamicValue, value)
