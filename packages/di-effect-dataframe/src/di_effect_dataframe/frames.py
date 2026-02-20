"""Dataframe adapters for Polars and Arrow.

Responsibility: Adapt dataframe adapters for Polars and Arrow.
Usage: Use to bridge external systems into di-effect.
Boundary: No orchestration or lifecycle management beyond the adapter surface.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Mapping
from typing import Optional

from di_effect_core.optional.core import optional

# ============================================================================
# Dependency Guard
# ============================================================================

_POLARS = optional('polars')
_PYARROW = optional('pyarrow')

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'create_polars_frame',
    'polars_to_arrow',
    'arrow_to_polars',
    'create_arrow_table',
]

# ============================================================================
# Public API
# ============================================================================


def create_polars_frame(
    data: Any,
    *,
    schema: Optional[Any] = None,
    polars_module: Optional[object] = None,
    **kwargs: Any,
) -> Any:
    """Create a Polars DataFrame from data."""
    module = polars_module or _POLARS.require('polars')
    frame_factory = getattr(module, 'DataFrame', None)
    if not callable(frame_factory):
        raise AttributeError('polars DataFrame factory not found')  # noqa: TRY004
    if schema is not None:
        kwargs = dict(kwargs)
        kwargs.setdefault('schema', schema)
    return frame_factory(data, **kwargs)


def polars_to_arrow(frame: Any) -> Any:
    """Convert a Polars DataFrame to a PyArrow Table."""
    converter = getattr(frame, 'to_arrow', None)
    if not callable(converter):
        raise AttributeError('polars DataFrame to_arrow method not found')  # noqa: TRY004
    return converter()


def arrow_to_polars(table: Any, *, polars_module: Optional[object] = None) -> Any:
    """Convert a PyArrow Table to a Polars DataFrame."""
    module = polars_module or _POLARS.require('polars')
    converter = getattr(module, 'from_arrow', None)
    if not callable(converter):
        raise AttributeError('polars from_arrow helper not found')  # noqa: TRY004
    return converter(table)


def create_arrow_table(
    data: Mapping[str, Any],
    *,
    arrow_module: Optional[object] = None,
) -> Any:
    """Create a PyArrow Table from a mapping."""
    module = arrow_module or _PYARROW.require('pyarrow')
    table_class = getattr(module, 'Table', None)
    from_pydict = getattr(table_class, 'from_pydict', None) if table_class else None
    if not callable(from_pydict):
        raise AttributeError('pyarrow Table.from_pydict not found')  # noqa: TRY004
    return from_pydict(dict(data))
