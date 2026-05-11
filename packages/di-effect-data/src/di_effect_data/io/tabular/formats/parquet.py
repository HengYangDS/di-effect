"""Parquet IO helpers.

Responsibility: Read and write parquet datasets through pandas, polars, or pyarrow runtimes.
Usage: Import when the payload boundary is a parquet dataset.
Boundary: Does not manage storage locations or runtime dependency policy.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional

import di_effect_data.io.tabular.dependencies as tabular_dependencies
from di_effect_core.exceptions.resolution.optional import DependencyError
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.optional.core import require_callable

# ============================================================================
# Public API
# ============================================================================


def read_parquet(  # noqa: C901
    path: str,
    *,
    pandas_module: Optional[object] = None,
    polars_module: Optional[object] = None,
    arrow_module: Optional[object] = None,
    **kwargs: object,
) -> object:
    """Read a parquet dataset using pandas, polars, or pyarrow."""
    path = normalize_non_empty_str(path, field='path')
    if pandas_module is not None:
        reader = getattr(pandas_module, 'read_parquet', None)
        if callable(reader):
            return reader(path, **kwargs)
    if polars_module is not None:
        reader = getattr(polars_module, 'read_parquet', None)
        if callable(reader):
            return reader(path, **kwargs)
    if arrow_module is not None:
        parquet_module = getattr(arrow_module, 'parquet', None)
        reader = getattr(parquet_module, 'read_table', None) if parquet_module else None
        reader = require_callable(reader, message='pyarrow.parquet.read_table not found')
        return reader(path, **kwargs)

    if pandas_module is None:
        pandas = tabular_dependencies.resolve_pandas(None)
        if pandas is not None:
            reader = getattr(pandas, 'read_parquet', None)
            if callable(reader):
                return reader(path, **kwargs)

    if polars_module is None:
        polars = tabular_dependencies.resolve_polars(None)
        if polars is not None:
            reader = getattr(polars, 'read_parquet', None)
            if callable(reader):
                return reader(path, **kwargs)

    arrow = arrow_module if arrow_module is not None else tabular_dependencies.resolve_pyarrow(None)
    if arrow is None:
        raise DependencyError('pandas, polars, or pyarrow is required to read parquet')
    parquet_module = getattr(arrow, 'parquet', None)
    reader = getattr(parquet_module, 'read_table', None) if parquet_module else None
    reader = require_callable(reader, message='pyarrow.parquet.read_table not found')
    return reader(path, **kwargs)


def write_parquet(
    data: object,
    path: str,
    *,
    pandas_module: Optional[object] = None,
    polars_module: Optional[object] = None,
    arrow_module: Optional[object] = None,
    **kwargs: object,
) -> object:
    """Write parquet using dataframe-native methods or pyarrow."""
    del pandas_module
    del polars_module

    path = normalize_non_empty_str(path, field='path')
    writer = getattr(data, 'to_parquet', None)
    if callable(writer):
        return writer(path, **kwargs)
    writer = getattr(data, 'write_parquet', None)
    if callable(writer):
        return writer(path, **kwargs)

    arrow = arrow_module if arrow_module is not None else tabular_dependencies.resolve_pyarrow(None)
    if arrow is None:
        raise DependencyError('pyarrow is required to write parquet without a DataFrame method')
    parquet_module = getattr(arrow, 'parquet', None)
    writer = getattr(parquet_module, 'write_table', None) if parquet_module else None
    writer = require_callable(writer, message='pyarrow.parquet.write_table not found')
    return writer(data, path, **kwargs)
