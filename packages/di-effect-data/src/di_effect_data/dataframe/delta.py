"""Delta Lake helpers.

Responsibility: Provide minimal helpers for Delta Lake tables.
Usage: Use to load Delta tables and materialize data.
Boundary: No table optimization or orchestration logic.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Mapping
from typing import Optional
from typing import Sequence

from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.optional.core import optional
from di_effect_core.optional.core import require_callable

# ============================================================================
# Dependency Guard
# ============================================================================

_DELTALAKE = optional('deltalake')

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'delta_table_to_arrow',
    'delta_table_to_pandas',
    'load_delta_table',
    'write_delta_table',
]

# ============================================================================
# Public API
# ============================================================================


def load_delta_table(
    path: str,
    *,
    storage_options: Optional[Mapping[str, object]] = None,
    module: Optional[object] = None,
    **kwargs: Any,
) -> object:
    """Load a Delta table.

    Args:
        path (str): Filesystem path.
        storage_options (Optional[Mapping[str, object]]): Input storage options.
        module (Optional[object]): Input module.
        **kwargs (Any): Keyword arguments.

    Returns:
        object: Computed result.
    """
    path = normalize_non_empty_str(path, field='path')
    deltalake = _resolve_deltalake(module)
    table_cls = getattr(deltalake, 'DeltaTable', None)
    table_cls = require_callable(table_cls, message='deltalake.DeltaTable not found')
    options = dict(storage_options or {})
    return table_cls(path, storage_options=options or None, **kwargs)


def delta_table_to_arrow(
    table: object,
    *,
    columns: Optional[Sequence[str]] = None,
    filters: Optional[Sequence[object]] = None,
    **kwargs: Any,
) -> object:
    """Materialize a Delta table as a PyArrow table.

    Args:
        table (object): Input table.
        columns (Optional[Sequence[str]]): Input columns.
        filters (Optional[Sequence[object]]): Input filters.
        **kwargs (Any): Keyword arguments.

    Returns:
        object: Computed result.
    """
    to_arrow = getattr(table, 'to_pyarrow_table', None)
    to_arrow = require_callable(to_arrow, message='table.to_pyarrow_table not found')
    return to_arrow(columns=columns, filters=filters, **kwargs)


def delta_table_to_pandas(
    table: object,
    *,
    columns: Optional[Sequence[str]] = None,
    filters: Optional[Sequence[object]] = None,
    **kwargs: Any,
) -> object:
    """Materialize a Delta table as a pandas DataFrame.

    Args:
        table (object): Input table.
        columns (Optional[Sequence[str]]): Input columns.
        filters (Optional[Sequence[object]]): Input filters.
        **kwargs (Any): Keyword arguments.

    Returns:
        object: Computed result.
    """
    to_pandas = getattr(table, 'to_pandas', None)
    if callable(to_pandas):
        return to_pandas(columns=columns, filters=filters, **kwargs)
    arrow_table = delta_table_to_arrow(table, columns=columns, filters=filters, **kwargs)
    to_pandas = getattr(arrow_table, 'to_pandas', None)
    to_pandas = require_callable(to_pandas, message='pyarrow.Table.to_pandas not found')
    return to_pandas()


def write_delta_table(
    path: str,
    data: object,
    *,
    mode: Optional[str] = None,
    storage_options: Optional[Mapping[str, object]] = None,
    module: Optional[object] = None,
    **kwargs: Any,
) -> object:
    """Write a Delta table using deltalake writer.

    Args:
        path (str): Filesystem path.
        data (object): Input data.
        mode (Optional[str]): Input mode.
        storage_options (Optional[Mapping[str, object]]): Input storage options.
        module (Optional[object]): Input module.
        **kwargs (Any): Keyword arguments.

    Returns:
        object: Computed result.
    """
    path = normalize_non_empty_str(path, field='path')
    deltalake = _resolve_deltalake(module)
    writer_module = getattr(deltalake, 'writer', None)
    writer = getattr(writer_module, 'write_deltalake', None) if writer_module else None
    if writer is None:
        writer = getattr(deltalake, 'write_deltalake', None)
    writer = require_callable(writer, message='deltalake.write_deltalake not found')
    options = dict(storage_options or {})
    payload = dict(kwargs)
    if mode is not None:
        payload['mode'] = mode
    return writer(path, data, storage_options=options or None, **payload)


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_deltalake(module: Optional[object]) -> object:
    """Resolve deltalake.

    Args:
        module (Optional[object]): Input module.

    Returns:
        object: Computed result.
    """
    if module is not None:
        return module
    return _DELTALAKE.require('di_effect_data.dataframe.delta')
