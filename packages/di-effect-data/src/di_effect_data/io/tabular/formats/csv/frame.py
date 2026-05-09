"""DataFrame-oriented CSV IO helpers.

Responsibility: Read and write CSV datasets through pandas or polars dataframe runtimes.
Usage: Import when the payload boundary is a dataframe-like object rather than row mappings.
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


def read_csv(  # noqa: C901
    path: str,
    *,
    pandas_module: Optional[object] = None,
    polars_module: Optional[object] = None,
    **kwargs: object,
) -> object:
    """Read a CSV dataset using pandas or polars."""
    path = normalize_non_empty_str(path, field='path')
    if pandas_module is not None:
        reader = getattr(pandas_module, 'read_csv', None)
        if callable(reader):
            return reader(path, **kwargs)
    if polars_module is not None:
        reader = getattr(polars_module, 'read_csv', None)
        if callable(reader):
            return reader(path, **kwargs)

    if pandas_module is None:
        pandas = tabular_dependencies.resolve_pandas(None)
        if pandas is not None:
            reader = getattr(pandas, 'read_csv', None)
            if callable(reader):
                return reader(path, **kwargs)

    if polars_module is None:
        polars = tabular_dependencies.resolve_polars(None)
        if polars is not None:
            reader = getattr(polars, 'read_csv', None)
            if callable(reader):
                return reader(path, **kwargs)

    raise DependencyError('pandas or polars is required to read csv')


def write_csv(
    data: object,
    path: str,
    *,
    pandas_module: Optional[object] = None,
    polars_module: Optional[object] = None,
    **kwargs: object,
) -> object:
    """Write CSV using pandas or polars."""
    path = normalize_non_empty_str(path, field='path')
    writer = getattr(data, 'to_csv', None)
    if callable(writer):
        return writer(path, **kwargs)
    writer = getattr(data, 'write_csv', None)
    if callable(writer):
        return writer(path, **kwargs)

    if pandas_module is not None:
        frame_class = getattr(pandas_module, 'DataFrame', None)
        frame_class = require_callable(frame_class, message='pandas DataFrame class not found')
        frame = frame_class(data)
        writer = getattr(frame, 'to_csv', None)
        writer = require_callable(writer, message='pandas DataFrame.to_csv not found')
        return writer(path, **kwargs)

    if polars_module is not None:
        frame_class = getattr(polars_module, 'DataFrame', None)
        frame_class = require_callable(frame_class, message='polars DataFrame class not found')
        frame = frame_class(data)
        writer = getattr(frame, 'write_csv', None)
        writer = require_callable(writer, message='polars DataFrame.write_csv not found')
        return writer(path, **kwargs)

    if pandas_module is None:
        pandas = tabular_dependencies.resolve_pandas(None)
        if pandas is not None:
            frame_class = getattr(pandas, 'DataFrame', None)
            frame_class = require_callable(frame_class, message='pandas DataFrame class not found')
            frame = frame_class(data)
            writer = getattr(frame, 'to_csv', None)
            writer = require_callable(writer, message='pandas DataFrame.to_csv not found')
            return writer(path, **kwargs)

    if polars_module is None:
        polars = tabular_dependencies.resolve_polars(None)
        if polars is not None:
            frame_class = getattr(polars, 'DataFrame', None)
            frame_class = require_callable(frame_class, message='polars DataFrame class not found')
            frame = frame_class(data)
            writer = getattr(frame, 'write_csv', None)
            writer = require_callable(writer, message='polars DataFrame.write_csv not found')
            return writer(path, **kwargs)

    raise DependencyError('pandas or polars is required to write csv')
