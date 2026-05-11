"""Memmap IO routines.

Responsibility: Read and write memmap-backed datasets and metadata.
Usage: Use within pipeline steps that operate on memmap data.
Boundary: Does not define pipeline semantics.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Iterable
from typing import List
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple
from typing import cast

from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_core.optional.core import require_callable
from di_effect_data.io.connectors.semantics import CONNECTOR_MEMMAP
from di_effect_data.io.connectors.semantics import SINK_PATH_KEY
from di_effect_data.io.connectors.semantics import SOURCE_PATH_KEY
from di_effect_data.memmap.runtime.dependencies import require_numpy
from di_effect_data.memmap.spec.artifacts.directory import MemmapDir
from di_effect_data.memmap.spec.artifacts.directory import MemmapDirSpec
from di_effect_data.memmap.spec.artifacts.file import MemmapSpec
from di_effect_data.memmap.spec.layout import MANIFEST_VERSION
from di_effect_data.memmap.spec.layout import normalize_layout_value
from di_effect_data.memmap.spec.metadata import MEMMAP_FILES_KEY
from di_effect_data.memmap.spec.metadata import MEMMAP_LAYOUT_KEY
from di_effect_data.memmap.spec.metadata import MEMMAP_SHAPE_KEY
from di_effect_data.memmap.spec.metadata import MEMMAP_SHARD_ROWS_KEY
from di_effect_data.memmap.spec.payload import memmap_dir_spec_from_metadata
from di_effect_data.memmap.spec.payload import memmap_spec_from_metadata
from di_effect_stdlib.config.loaders.formats.json.load import load_json_mapping
from di_effect_stdlib.config.loaders.formats.json.write import write_json_document

# ============================================================================
# Public API
# ============================================================================


def open_memmap(spec: MemmapSpec, *, module: Optional[object] = None) -> DynamicValue:
    """Open a numpy memmap for a spec."""
    np = require_numpy(module)
    return np.memmap(
        spec.path,
        mode=spec.mode,
        dtype=np.dtype(spec.dtype),
        shape=spec.shape,
        order=spec.order,
        offset=spec.offset,
    )


def open_memmap_dir(spec: MemmapDirSpec, *, module: Optional[object] = None) -> MemmapDir:
    """Open a directory-based memmap dataset."""
    np = require_numpy(module)
    base_dir = Path(spec.path)
    files = list(spec.files)
    manifest: Mapping[str, object] = {}
    if not files:
        manifest = _load_manifest(_manifest_path(spec))
        files_value = manifest.get('files')
        if isinstance(files_value, (list, tuple)):
            files = _manifest_files(files_value)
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
    module: Optional[object] = None,
) -> object:
    """Read a memmap source described by metadata."""
    layout = normalize_layout_value(metadata.get(MEMMAP_LAYOUT_KEY))
    if layout == 'dir':
        dir_spec = memmap_dir_spec_from_metadata(
            metadata,
            path_key=SOURCE_PATH_KEY,
            default_mode='r',
        )
        return open_memmap_dir(dir_spec, module=module)
    file_spec = memmap_spec_from_metadata(
        metadata,
        path_key=SOURCE_PATH_KEY,
        default_mode='r',
    )
    return open_memmap(file_spec, module=module)


def write_memmap_sink(
    metadata: Mapping[str, object],
    data: object,
    *,
    module: Optional[object] = None,
) -> object:
    """Write data to a memmap sink described by metadata."""
    layout = normalize_layout_value(metadata.get(MEMMAP_LAYOUT_KEY))
    if layout == 'dir':
        dir_spec = memmap_dir_spec_from_metadata(
            metadata,
            path_key=SINK_PATH_KEY,
            default_mode='w+',
        )
        np = require_numpy(module)
        base_dir = Path(dir_spec.path)
        base_dir.mkdir(parents=True, exist_ok=True)
        chunks = list(_resolve_chunks(data, dir_spec))
        if not chunks:
            raise ValueError('memmap dir sink requires at least one chunk')
        files = list(dir_spec.files) if dir_spec.files else []
        if not files:
            files = [f'part-{index:04d}.dat' for index in range(len(chunks))]
        if len(files) != len(chunks):
            message = f'{MEMMAP_FILES_KEY} length must match chunk count'
            raise ValueError(message)
        for chunk, filename in zip(chunks, files):
            chunk_shape = _shape_from_chunk(chunk)
            if chunk_shape != dir_spec.shape:
                message = f'memmap chunk shape must match {MEMMAP_SHAPE_KEY}'
                raise ValueError(message)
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
        path_key=SINK_PATH_KEY,
        default_mode='w+',
    )
    np = require_numpy(module)
    target = open_memmap(file_spec, module=np)
    target[...] = data
    target.flush()
    try:
        return int(target.shape[0])
    except (AttributeError, RuntimeError, TypeError, ValueError):
        return data


def register_memmap_io(io_manager: object, *, module: Optional[object] = None) -> None:
    """Register memmap IO handlers on an IO manager."""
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

    def _read(meta: Mapping[str, object]) -> object:
        return read_memmap_source(meta, module=module)

    def _write(meta: Mapping[str, object], payload: object) -> object:
        return write_memmap_sink(meta, payload, module=module)

    register_source(CONNECTOR_MEMMAP, _read)
    register_sink(CONNECTOR_MEMMAP, _write)


# ============================================================================
# Private Helpers
# ============================================================================


def _manifest_path(spec: MemmapDirSpec) -> Path:
    """Return manifest path."""
    return Path(spec.path) / spec.manifest


def _load_manifest(path: Path) -> Mapping[str, object]:
    """Load manifest."""
    if not path.exists():
        raise FileNotFoundError('memmap manifest not found')
    return load_json_mapping(path)


def _manifest_files(value: Sequence[object]) -> List[str]:
    """Return normalized file names from a memmap manifest."""
    files = []
    for item in value:
        if not isinstance(item, str):
            raise TypeError('memmap manifest files must be strings')
        files.append(item)
    return files


def _build_manifest(
    spec: MemmapDirSpec,
    files: Sequence[str],
    *,
    rows_total: Optional[int] = None,
) -> Mapping[str, object]:
    """Build manifest."""
    if rows_total is None:
        rows_total = len(files) * spec.shape[0]
    shard_rows = spec.shard_rows or spec.shape[0]
    return {
        'version': MANIFEST_VERSION,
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
    """Return shape from chunk."""
    if hasattr(chunk, 'shape'):
        shape = chunk.shape
        if isinstance(shape, tuple):
            return _int_tuple(shape)
        if isinstance(shape, (list, tuple)):
            return _int_tuple(shape)
    if isinstance(chunk, (list, tuple)):
        if not chunk:
            raise ValueError('memmap chunk cannot be empty')
        first = chunk[0]
        if isinstance(first, (list, tuple)):
            return (len(chunk), len(first))
        return (len(chunk),)
    raise TypeError('memmap chunk must be array-like')


def _int_tuple(values: Iterable[object]) -> Tuple[int, ...]:
    """Return one tuple of integer dimensions from an array shape payload."""
    return tuple(dim if isinstance(dim, int) else int(str(dim)) for dim in values)


def _is_chunk_sequence(value: object, spec: MemmapDirSpec) -> bool:
    """Return whether chunk sequence."""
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
    """Resolve chunks."""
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
            message = f'{MEMMAP_SHAPE_KEY}[0] must equal {MEMMAP_SHARD_ROWS_KEY} for dir layout'
            raise ValueError(message)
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
