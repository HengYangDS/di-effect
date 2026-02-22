"""Dataframe IO adapters.

Responsibility: Normalize IO for pandas, polars, and pyarrow frames.
Usage: Use to load or persist dataframes with unified options.
Boundary: Does not orchestrate storage backends.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Optional

from di_effect_core.exceptions.optional import DependencyError
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.optional.core import optional

# ============================================================================
# Dependency Guard
# ============================================================================

_PANDAS = optional('pandas')
_POLARS = optional('polars')
_PYARROW = optional('pyarrow')

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'create_pandas_frame',
    'read_csv',
    'write_csv',
    'read_parquet',
    'write_parquet',
    'read_feather',
    'write_feather',
]

# ============================================================================
# Public API
# ============================================================================


def create_pandas_frame(
    data: Any,
    *,
    pandas_module: Optional[object] = None,
    **kwargs: Any,
) -> Any:
    """Create a pandas DataFrame from data."""
    module = _resolve_pandas(pandas_module)
    if module is None:
        raise DependencyError('pandas is required to build a DataFrame')
    frame_class = getattr(module, 'DataFrame', None)
    if not callable(frame_class):
        raise AttributeError('pandas DataFrame class not found')  # noqa: TRY004
    return frame_class(data, **kwargs)


def read_csv(
    path: str,
    *,
    pandas_module: Optional[object] = None,
    polars_module: Optional[object] = None,
    **kwargs: Any,
) -> Any:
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

    module = _resolve_pandas(pandas_module)
    if module is not None:
        reader = getattr(module, 'read_csv', None)
        if callable(reader):
            return reader(path, **kwargs)

    polars = _resolve_polars(polars_module)
    if polars is not None:
        reader = getattr(polars, 'read_csv', None)
        if callable(reader):
            return reader(path, **kwargs)

    raise DependencyError('pandas or polars is required to read csv')


def write_csv(  # noqa: C901
    data: Any,
    path: str,
    *,
    pandas_module: Optional[object] = None,
    polars_module: Optional[object] = None,
    **kwargs: Any,
) -> Any:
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
        if not callable(frame_class):
            raise AttributeError('pandas DataFrame class not found')
        frame = frame_class(data)
        writer = getattr(frame, 'to_csv', None)
        if not callable(writer):
            raise AttributeError('pandas DataFrame.to_csv not found')
        return writer(path, **kwargs)

    if polars_module is not None:
        frame_class = getattr(polars_module, 'DataFrame', None)
        if not callable(frame_class):
            raise AttributeError('polars DataFrame class not found')
        frame = frame_class(data)
        writer = getattr(frame, 'write_csv', None)
        if not callable(writer):
            raise AttributeError('polars DataFrame.write_csv not found')
        return writer(path, **kwargs)

    module = _resolve_pandas(pandas_module)
    if module is not None:
        frame_class = getattr(module, 'DataFrame', None)
        if not callable(frame_class):
            raise AttributeError('pandas DataFrame class not found')
        frame = frame_class(data)
        writer = getattr(frame, 'to_csv', None)
        if not callable(writer):
            raise AttributeError('pandas DataFrame.to_csv not found')
        return writer(path, **kwargs)

    polars = _resolve_polars(polars_module)
    if polars is not None:
        frame_class = getattr(polars, 'DataFrame', None)
        if not callable(frame_class):
            raise AttributeError('polars DataFrame class not found')
        frame = frame_class(data)
        writer = getattr(frame, 'write_csv', None)
        if not callable(writer):
            raise AttributeError('polars DataFrame.write_csv not found')
        return writer(path, **kwargs)

    raise DependencyError('pandas or polars is required to write csv')


def read_parquet(  # noqa: C901
    path: str,
    *,
    pandas_module: Optional[object] = None,
    polars_module: Optional[object] = None,
    arrow_module: Optional[object] = None,
    **kwargs: Any,
) -> Any:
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
        if not callable(reader):
            raise AttributeError('pyarrow.parquet.read_table not found')
        return reader(path, **kwargs)
    module = _resolve_pandas(pandas_module)
    if module is not None:
        reader = getattr(module, 'read_parquet', None)
        if callable(reader):
            return reader(path, **kwargs)

    polars = _resolve_polars(polars_module)
    if polars is not None:
        reader = getattr(polars, 'read_parquet', None)
        if callable(reader):
            return reader(path, **kwargs)

    arrow = _resolve_pyarrow(arrow_module)
    if arrow is None:
        raise DependencyError('pandas, polars, or pyarrow is required to read parquet')
    parquet_module = getattr(arrow, 'parquet', None)
    reader = getattr(parquet_module, 'read_table', None) if parquet_module else None
    if not callable(reader):
        raise AttributeError('pyarrow.parquet.read_table not found')  # noqa: TRY004
    return reader(path, **kwargs)


def write_parquet(
    data: Any,
    path: str,
    *,
    pandas_module: Optional[object] = None,
    polars_module: Optional[object] = None,
    arrow_module: Optional[object] = None,
    **kwargs: Any,
) -> Any:
    """Write parquet using pandas, polars, or pyarrow."""
    path = normalize_non_empty_str(path, field='path')
    writer = getattr(data, 'to_parquet', None)
    if callable(writer):
        return writer(path, **kwargs)
    writer = getattr(data, 'write_parquet', None)
    if callable(writer):
        return writer(path, **kwargs)

    _ = _resolve_pandas(pandas_module)
    _ = _resolve_polars(polars_module)
    arrow = _resolve_pyarrow(arrow_module)
    if arrow is None:
        raise DependencyError('pyarrow is required to write parquet without a DataFrame method')
    parquet_module = getattr(arrow, 'parquet', None)
    writer = getattr(parquet_module, 'write_table', None) if parquet_module else None
    if not callable(writer):
        raise AttributeError('pyarrow.parquet.write_table not found')  # noqa: TRY004
    return writer(data, path, **kwargs)


def read_feather(  # noqa: C901
    path: str,
    *,
    pandas_module: Optional[object] = None,
    polars_module: Optional[object] = None,
    arrow_module: Optional[object] = None,
    **kwargs: Any,
) -> Any:
    """Read a feather dataset using pandas, polars, or pyarrow."""
    path = normalize_non_empty_str(path, field='path')
    if pandas_module is not None:
        reader = getattr(pandas_module, 'read_feather', None)
        if callable(reader):
            return reader(path, **kwargs)
    if polars_module is not None:
        reader = getattr(polars_module, 'read_ipc', None)
        if callable(reader):
            return reader(path, **kwargs)
    if arrow_module is not None:
        feather_module = getattr(arrow_module, 'feather', None)
        reader = getattr(feather_module, 'read_table', None) if feather_module else None
        if not callable(reader):
            raise AttributeError('pyarrow.feather.read_table not found')
        return reader(path, **kwargs)
    module = _resolve_pandas(pandas_module)
    if module is not None:
        reader = getattr(module, 'read_feather', None)
        if callable(reader):
            return reader(path, **kwargs)

    polars = _resolve_polars(polars_module)
    if polars is not None:
        reader = getattr(polars, 'read_ipc', None)
        if callable(reader):
            return reader(path, **kwargs)

    arrow = _resolve_pyarrow(arrow_module)
    if arrow is None:
        raise DependencyError('pandas, polars, or pyarrow is required to read feather')
    feather_module = getattr(arrow, 'feather', None)
    reader = getattr(feather_module, 'read_table', None) if feather_module else None
    if not callable(reader):
        raise AttributeError('pyarrow.feather.read_table not found')  # noqa: TRY004
    return reader(path, **kwargs)


def write_feather(
    data: Any,
    path: str,
    *,
    pandas_module: Optional[object] = None,
    polars_module: Optional[object] = None,
    arrow_module: Optional[object] = None,
    **kwargs: Any,
) -> Any:
    """Write feather using pandas, polars, or pyarrow."""
    path = normalize_non_empty_str(path, field='path')
    writer = getattr(data, 'to_feather', None)
    if callable(writer):
        return writer(path, **kwargs)
    writer = getattr(data, 'write_ipc', None)
    if callable(writer):
        return writer(path, **kwargs)

    _ = _resolve_pandas(pandas_module)
    _ = _resolve_polars(polars_module)
    arrow = _resolve_pyarrow(arrow_module)
    if arrow is None:
        raise DependencyError('pyarrow is required to write feather without a DataFrame method')
    feather_module = getattr(arrow, 'feather', None)
    writer = getattr(feather_module, 'write_feather', None) if feather_module else None
    if not callable(writer):
        raise AttributeError('pyarrow.feather.write_feather not found')  # noqa: TRY004
    return writer(data, path, **kwargs)


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_pandas(module: Optional[object]) -> Optional[object]:
    """Resolve pandas."""
    if module is not None:
        return module
    try:
        return _PANDAS.require('pandas')
    except DependencyError:
        return None


def _resolve_pyarrow(module: Optional[object]) -> Optional[object]:
    """Resolve pyarrow."""
    if module is not None:
        return module
    try:
        return _PYARROW.require('pyarrow')
    except DependencyError:
        return None


def _resolve_polars(module: Optional[object]) -> Optional[object]:
    """Resolve polars."""
    if module is not None:
        return module
    try:
        return _POLARS.require('polars')
    except DependencyError:
        return None
