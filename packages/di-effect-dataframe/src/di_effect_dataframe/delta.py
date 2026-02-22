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
    """Load a Delta table."""
    path = normalize_non_empty_str(path, field='path')
    deltalake = _resolve_deltalake(module)
    table_cls = getattr(deltalake, 'DeltaTable', None)
    if not callable(table_cls):
        raise AttributeError('deltalake.DeltaTable not found')  # noqa: TRY004
    options = dict(storage_options or {})
    return table_cls(path, storage_options=options or None, **kwargs)


def delta_table_to_arrow(
    table: object,
    *,
    columns: Optional[Sequence[str]] = None,
    filters: Optional[Sequence[object]] = None,
    **kwargs: Any,
) -> object:
    """Materialize a Delta table as a PyArrow table."""
    to_arrow = getattr(table, 'to_pyarrow_table', None)
    if not callable(to_arrow):
        raise AttributeError('table.to_pyarrow_table not found')  # noqa: TRY004
    return to_arrow(columns=columns, filters=filters, **kwargs)


def delta_table_to_pandas(
    table: object,
    *,
    columns: Optional[Sequence[str]] = None,
    filters: Optional[Sequence[object]] = None,
    **kwargs: Any,
) -> object:
    """Materialize a Delta table as a pandas DataFrame."""
    to_pandas = getattr(table, 'to_pandas', None)
    if callable(to_pandas):
        return to_pandas(columns=columns, filters=filters, **kwargs)
    arrow_table = delta_table_to_arrow(table, columns=columns, filters=filters, **kwargs)
    to_pandas = getattr(arrow_table, 'to_pandas', None)
    if not callable(to_pandas):
        raise AttributeError('pyarrow.Table.to_pandas not found')  # noqa: TRY004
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
    """Write a Delta table using deltalake writer."""
    path = normalize_non_empty_str(path, field='path')
    deltalake = _resolve_deltalake(module)
    writer_module = getattr(deltalake, 'writer', None)
    writer = getattr(writer_module, 'write_deltalake', None) if writer_module else None
    if writer is None:
        writer = getattr(deltalake, 'write_deltalake', None)
    if not callable(writer):
        raise AttributeError('deltalake.write_deltalake not found')  # noqa: TRY004
    options = dict(storage_options or {})
    payload = dict(kwargs)
    if mode is not None:
        payload['mode'] = mode
    return writer(path, data, storage_options=options or None, **payload)


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_deltalake(module: Optional[object]) -> object:
    """Resolve deltalake."""
    if module is not None:
        return module
    return _DELTALAKE.require('di_effect_dataframe.delta')
