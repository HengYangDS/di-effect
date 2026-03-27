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
from di_effect_core.optional.core import require_callable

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
    """Create a Polars DataFrame from data.

    Args:
        data (Any): Source data used to build the dataframe.
        schema (Optional[Any]): Optional schema forwarded to Polars.
        polars_module (Optional[object]): Optional Polars module override.
        **kwargs (Any): Additional keyword arguments forwarded to the dataframe factory.

    Returns:
        Any: Polars dataframe-like object.
    """
    module = polars_module or _POLARS.require('polars')
    frame_factory = getattr(module, 'DataFrame', None)
    frame_factory = require_callable(frame_factory, message='polars DataFrame factory not found')
    if schema is not None:
        kwargs = dict(kwargs)
        kwargs.setdefault('schema', schema)
    return frame_factory(data, **kwargs)


def polars_to_arrow(frame: Any) -> Any:
    """Convert a Polars DataFrame to a PyArrow Table.

    Args:
        frame (Any): Polars dataframe-like object.

    Returns:
        Any: PyArrow table-like object.
    """
    converter = getattr(frame, 'to_arrow', None)
    converter = require_callable(converter, message='polars DataFrame to_arrow method not found')
    return converter()


def arrow_to_polars(table: Any, *, polars_module: Optional[object] = None) -> Any:
    """Convert a PyArrow Table to a Polars DataFrame.

    Args:
        table (Any): PyArrow table-like object.
        polars_module (Optional[object]): Optional Polars module override.

    Returns:
        Any: Polars dataframe-like object.
    """
    module = polars_module or _POLARS.require('polars')
    converter = getattr(module, 'from_arrow', None)
    converter = require_callable(converter, message='polars from_arrow helper not found')
    return converter(table)


def create_arrow_table(
    data: Mapping[str, Any],
    *,
    arrow_module: Optional[object] = None,
) -> Any:
    """Create a PyArrow Table from a mapping.

    Args:
        data (Mapping[str, Any]): Mapping used to build the table.
        arrow_module (Optional[object]): Optional PyArrow module override.

    Returns:
        Any: PyArrow table-like object.
    """
    module = arrow_module or _PYARROW.require('pyarrow')
    table_class = getattr(module, 'Table', None)
    from_pydict = getattr(table_class, 'from_pydict', None) if table_class else None
    from_pydict = require_callable(from_pydict, message='pyarrow Table.from_pydict not found')
    return from_pydict(dict(data))
