"""Memmap IO routines.

Responsibility: Read and write memmap-backed datasets and metadata.
Usage: Use within pipeline steps that operate on memmap data.
Boundary: Does not define pipeline semantics.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Any
from typing import Iterable
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple
from typing import cast

from di_effect_core.optional.core import require_callable
from di_effect_data.memmap.runtime import _require_numpy
from di_effect_data.memmap.spec import _MANIFEST_VERSION
from di_effect_data.memmap.spec import MemmapDir
from di_effect_data.memmap.spec import MemmapDirSpec
from di_effect_data.memmap.spec import MemmapSpec
from di_effect_data.memmap.spec import _normalize_layout
from di_effect_data.memmap.spec import memmap_dir_spec_from_metadata
from di_effect_data.memmap.spec import memmap_spec_from_metadata
from di_effect_stdlib.config.loaders.files import load_json_mapping
from di_effect_stdlib.config.loaders.files import write_json_document

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'open_memmap',
    'open_memmap_dir',
    'read_memmap_source',
    'register_memmap_io',
    'write_memmap_sink',
]

# ============================================================================
# Public API
# ============================================================================


def open_memmap(spec: MemmapSpec, *, module: Optional[Any] = None) -> Any:
    """Open a numpy memmap for a spec.

    Args:
        spec (MemmapSpec): Memmap specification.
        module (Optional[Any]): Optional numpy module override.

    Returns:
        Any: Opened numpy memmap instance.
    """
    np = _require_numpy(module)
    return np.memmap(
        spec.path,
        mode=spec.mode,
        dtype=np.dtype(spec.dtype),
        shape=spec.shape,
        order=spec.order,
        offset=spec.offset,
    )


def open_memmap_dir(spec: MemmapDirSpec, *, module: Optional[Any] = None) -> MemmapDir:
    """Open a directory-based memmap dataset.

    Args:
        spec (MemmapDirSpec): Memmap directory specification.
        module (Optional[Any]): Optional numpy module override.

    Returns:
        MemmapDir: Loaded memmap directory wrapper.

    Raises:
        TypeError: If manifest files are invalid.
        ValueError: If manifest files are missing.
    """
    np = _require_numpy(module)
    base_dir = Path(spec.path)
    files = list(spec.files)
    manifest: Mapping[str, object] = {}
    if not files:
        manifest = _load_manifest(_manifest_path(spec))
        files_value = manifest.get('files')
        if isinstance(files_value, (list, tuple)):
            files = list(files_value)
        elif files_value is not None:
            raise TypeError('memmap manifest files must be a list or tuple')
    if not files:
        raise ValueError('memmap directory requires manifest files')
    arrays = []
    for name in files:
        file_path = base_dir / name
        arr_spec = MemmapSpec(
            path=str(file_path),
            dtype=spec.dtype,
            shape=spec.shape,
            mode=spec.mode,
            order=spec.order,
            offset=spec.offset,
        )
        arrays.append(open_memmap(arr_spec, module=np))
    if not manifest:
        manifest = _build_manifest(spec, files)
    return MemmapDir(
        spec=spec,
        files=tuple(files),
        arrays=tuple(arrays),
        manifest=manifest,
    )


def read_memmap_source(
    metadata: Mapping[str, object],
    *,
    module: Optional[Any] = None,
) -> Any:
    """Read a memmap source described by metadata.

    Args:
        metadata (Mapping[str, object]): Source metadata mapping.
        module (Optional[Any]): Optional numpy module override.

    Returns:
        Any: Memmap directory wrapper or numpy memmap instance.
    """
    layout = _normalize_layout(metadata.get('memmap.layout'))
    if layout == 'dir':
        dir_spec = memmap_dir_spec_from_metadata(
            metadata,
            path_key='source.path',
            default_mode='r',
        )
        return open_memmap_dir(dir_spec, module=module)
    file_spec = memmap_spec_from_metadata(
        metadata,
        path_key='source.path',
        default_mode='r',
    )
    return open_memmap(file_spec, module=module)


def write_memmap_sink(
    metadata: Mapping[str, object],
    data: object,
    *,
    module: Optional[Any] = None,
) -> object:
    """Write data to a memmap sink described by metadata.

    Args:
        metadata (Mapping[str, object]): Sink metadata mapping.
        data (object): Data to write.
        module (Optional[Any]): Optional numpy module override.

    Returns:
        object: Row count when available, otherwise the written data.

    Raises:
        ValueError: If chunk or file metadata is inconsistent.
    """
    layout = _normalize_layout(metadata.get('memmap.layout'))
    if layout == 'dir':
        dir_spec = memmap_dir_spec_from_metadata(
            metadata,
            path_key='sink.path',
            default_mode='w+',
        )
        np = _require_numpy(module)
        base_dir = Path(dir_spec.path)
        base_dir.mkdir(parents=True, exist_ok=True)
        chunks = list(_resolve_chunks(data, dir_spec))
        if not chunks:
            raise ValueError('memmap dir sink requires at least one chunk')
        files = list(dir_spec.files) if dir_spec.files else []
        if not files:
            files = ['part-{0:04d}.dat'.format(index) for index in range(len(chunks))]
        if len(files) != len(chunks):
            raise ValueError('memmap.files length must match chunk count')
        for chunk, filename in zip(chunks, files):
            chunk_shape = _shape_from_chunk(chunk)
            if chunk_shape != dir_spec.shape:
                raise ValueError('memmap chunk shape must match memmap.shape')
            target = open_memmap(
                MemmapSpec(
                    path=str(base_dir / filename),
                    dtype=dir_spec.dtype,
                    shape=dir_spec.shape,
                    mode=dir_spec.mode,
                    order=dir_spec.order,
                    offset=dir_spec.offset,
                ),
                module=np,
            )
            target[...] = chunk
            target.flush()
        rows_total = len(chunks) * dir_spec.shape[0]
        manifest = _build_manifest(dir_spec, files, rows_total=rows_total)
        write_json_document(
            _manifest_path(dir_spec),
            manifest,
            indent=2,
            encoding='utf-8',
        )
        return rows_total
    file_spec = memmap_spec_from_metadata(
        metadata,
        path_key='sink.path',
        default_mode='w+',
    )
    np = _require_numpy(module)
    target = open_memmap(file_spec, module=np)
    target[...] = data
    target.flush()
    try:
        return int(target.shape[0])
    except (AttributeError, RuntimeError, TypeError, ValueError):
        return data


def register_memmap_io(io_manager: object, *, module: Optional[Any] = None) -> None:
    """Register memmap IO handlers on an IO manager.

    Args:
        io_manager (object): IO manager with register_source/register_sink methods.
        module (Optional[Any]): Optional numpy module override.

    Raises:
        AttributeError: If the IO manager does not support required methods.
    """
    source_message = 'io_manager must support register_source'
    sink_message = 'io_manager must support register_sink'
    try:
        register_source = require_callable(
            getattr(io_manager, 'register_source', None),
            message=source_message,
        )
    except AttributeError as exc:
        raise AttributeError(source_message) from exc
    try:
        register_sink = require_callable(
            getattr(io_manager, 'register_sink', None),
            message=sink_message,
        )
    except AttributeError as exc:
        raise AttributeError(sink_message) from exc

    def _read(meta: Mapping[str, object]) -> Any:
        return read_memmap_source(meta, module=module)

    def _write(meta: Mapping[str, object], payload: object) -> object:
        return write_memmap_sink(meta, payload, module=module)

    register_source('memmap', _read)
    register_sink('memmap', _write)


# ============================================================================
# Private Helpers
# ============================================================================


def _manifest_path(spec: MemmapDirSpec) -> Path:
    """Return manifest path.

    Args:
        spec (MemmapDirSpec): Input spec.

    Returns:
        Path: Computed result.
    """
    return Path(spec.path) / spec.manifest


def _load_manifest(path: Path) -> Mapping[str, object]:
    """Load manifest.

    Args:
        path (Path): Filesystem path.

    Returns:
        Mapping[str, object]: Parsed manifest payload.

    Raises:
        FileNotFoundError: When the manifest file is missing.
        TypeError: When the manifest payload is not a JSON object.
    """
    if not path.exists():
        raise FileNotFoundError('memmap manifest not found')
    return load_json_mapping(path)


def _build_manifest(
    spec: MemmapDirSpec,
    files: Sequence[str],
    *,
    rows_total: Optional[int] = None,
) -> Mapping[str, object]:
    """Build manifest.

    Args:
        spec (MemmapDirSpec): Input spec.
        files (Sequence[str]): Input files.
        rows_total (Optional[int]): Input rows total.

    Returns:
        Mapping[str, object]: Computed result.
    """
    if rows_total is None:
        rows_total = len(files) * spec.shape[0]
    shard_rows = spec.shard_rows or spec.shape[0]
    return {
        'version': _MANIFEST_VERSION,
        'layout': 'dir',
        'dtype': spec.dtype,
        'shape': list(spec.shape),
        'order': spec.order,
        'offset': spec.offset,
        'shard_rows': shard_rows,
        'rows_total': rows_total,
        'files': list(files),
    }


def _shape_from_chunk(chunk: object) -> Tuple[int, ...]:
    """Return shape from chunk.

    Args:
        chunk (object): Input chunk.

    Returns:
        Tuple[int, ...]: Computed result.

    Raises:
        ValueError: Raised when the operation fails.
        TypeError: Raised when the operation fails.
    """
    if hasattr(chunk, 'shape'):
        shape = chunk.shape
        if isinstance(shape, tuple):
            return shape
        if isinstance(shape, (list, tuple)):
            return tuple(shape)
    if isinstance(chunk, (list, tuple)):
        if not chunk:
            raise ValueError('memmap chunk cannot be empty')
        first = chunk[0]
        if isinstance(first, (list, tuple)):
            return (len(chunk), len(first))
        return (len(chunk),)
    raise TypeError('memmap chunk must be array-like')


def _is_chunk_sequence(value: object, spec: MemmapDirSpec) -> bool:
    """Return whether chunk sequence.

    Args:
        value (object): Input value.
        spec (MemmapDirSpec): Input spec.

    Returns:
        bool: Computed result.
    """
    if not isinstance(value, (list, tuple)):
        return False
    if not value:
        return False
    try:
        for item in value:
            if _shape_from_chunk(item) != spec.shape:
                return False
    except (AttributeError, RuntimeError, TypeError, ValueError):
        return False
    return True


def _resolve_chunks(data: object, spec: MemmapDirSpec) -> Sequence[object]:  # noqa: C901
    """Resolve chunks.

    Args:
        data (object): Input data.
        spec (MemmapDirSpec): Input spec.

    Returns:
        Sequence[object]: Computed result.

    Raises:
        ValueError: Raised when the operation fails.
    """
    if isinstance(data, MemmapDir):
        return list(data.arrays)
    if isinstance(data, (list, tuple)):
        if spec.files and len(data) == len(spec.files) and _is_chunk_sequence(data, spec):
            return list(data)
        if _is_chunk_sequence(data, spec):
            return list(data)
    if spec.shard_rows is not None:
        shard_rows = spec.shard_rows
        total_rows = None
        if hasattr(data, 'shape'):
            shape = _shape_from_chunk(data)
            total_rows = shape[0]
        elif isinstance(data, (list, tuple)):
            total_rows = len(data)
        if total_rows is None:
            raise ValueError('memmap shard_rows requires array-like data')
        if shard_rows <= 0:
            raise ValueError('memmap shard_rows must be positive')
        if spec.shape[0] != shard_rows:
            raise ValueError('memmap.shape[0] must equal memmap.shard.rows for dir layout')
        if total_rows % shard_rows != 0:
            raise ValueError('memmap shard_rows must divide total rows')
        chunks = []
        for start in range(0, total_rows, shard_rows):
            end = start + shard_rows
            if hasattr(data, '__getitem__'):
                chunk = cast(Sequence[object], data)[start:end]
            else:
                chunk = list(cast(Iterable[object], data))[start:end]
            chunks.append(chunk)
        return chunks
    return [data]
