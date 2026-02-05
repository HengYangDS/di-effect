"""Memmap helpers for data-platform IO and low-code pipelines."""

import json
from pathlib import Path
from typing import Any
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_compat.patches import frozen
from di_effect_core.exceptions import DependencyError
from di_effect_core.normalize import normalize_non_empty_str
from di_effect_core.optional import optional
from di_effect_data.pipeline import extract_step
from di_effect_data.pipeline import load_step
from di_effect_data.pipeline import StepSpec

__all__ = [
    'MemmapDir',
    'MemmapDirSpec',
    'MemmapSpec',
    'format_memmap_shape',
    'memmap_metadata',
    'memmap_dir_spec_from_metadata',
    'memmap_spec_from_metadata',
    'memmap_source_step',
    'memmap_sink_step',
    'open_memmap',
    'open_memmap_dir',
    'read_memmap_source',
    'register_memmap_io',
    'write_memmap_sink',
]

NUMPY = optional('numpy')

_ALLOWED_MODES = ('r', 'r+', 'w+', 'c')
_ALLOWED_ORDERS = ('C', 'F')
_ALLOWED_LAYOUTS = ('file', 'dir')
_DEFAULT_MANIFEST_NAME = 'memmap.manifest.json'
_MANIFEST_VERSION = 1


@frozen
class MemmapSpec:
    """Normalized memmap spec."""

    path: str
    dtype: str
    shape: Tuple[int, ...]
    mode: str = 'r'
    order: str = 'C'
    offset: int = 0

    def __attrs_post_init__(self) -> None:
        object.__setattr__(self, 'path', normalize_non_empty_str(self.path, field='path'))
        object.__setattr__(self, 'dtype', normalize_non_empty_str(self.dtype, field='dtype'))
        if not isinstance(self.shape, tuple) or not self.shape:
            raise ValueError('shape must be a non-empty tuple')
        for dim in self.shape:
            if not isinstance(dim, int) or dim <= 0:
                raise ValueError('shape dimensions must be positive integers')
        if self.mode not in _ALLOWED_MODES:
            raise ValueError(f'mode must be one of {_ALLOWED_MODES}')
        if self.order not in _ALLOWED_ORDERS:
            raise ValueError(f'order must be one of {_ALLOWED_ORDERS}')
        if not isinstance(self.offset, int) or self.offset < 0:
            raise ValueError('offset must be a non-negative integer')


@frozen
class MemmapDirSpec:
    """Normalized memmap directory spec."""

    path: str
    dtype: str
    shape: Tuple[int, ...]
    mode: str = 'r'
    order: str = 'C'
    offset: int = 0
    manifest: str = _DEFAULT_MANIFEST_NAME
    shard_rows: Optional[int] = None
    files: Tuple[str, ...] = ()

    def __attrs_post_init__(self) -> None:
        object.__setattr__(self, 'path', normalize_non_empty_str(self.path, field='path'))
        object.__setattr__(self, 'dtype', normalize_non_empty_str(self.dtype, field='dtype'))
        if not isinstance(self.shape, tuple) or not self.shape:
            raise ValueError('shape must be a non-empty tuple')
        for dim in self.shape:
            if not isinstance(dim, int) or dim <= 0:
                raise ValueError('shape dimensions must be positive integers')
        if self.mode not in _ALLOWED_MODES:
            raise ValueError(f'mode must be one of {_ALLOWED_MODES}')
        if self.order not in _ALLOWED_ORDERS:
            raise ValueError(f'order must be one of {_ALLOWED_ORDERS}')
        if not isinstance(self.offset, int) or self.offset < 0:
            raise ValueError('offset must be a non-negative integer')
        object.__setattr__(self, 'manifest', normalize_non_empty_str(self.manifest, field='memmap.manifest'))
        if self.shard_rows is not None:
            if not isinstance(self.shard_rows, int) or isinstance(self.shard_rows, bool) or self.shard_rows <= 0:
                raise ValueError('shard_rows must be a positive integer')
        if self.files:
            for name in self.files:
                normalize_non_empty_str(name, field='memmap.files')


@frozen
class MemmapDir:
    """Loaded memmap directory."""

    spec: MemmapDirSpec
    files: Tuple[str, ...]
    arrays: Tuple[Any, ...]
    manifest: Mapping[str, object]


def _require_numpy(module: Optional[Any]) -> Any:
    if module is not None:
        return module
    try:
        return NUMPY.require('numpy')
    except Exception as exc:
        raise DependencyError('numpy is required for memmap support') from exc


def _coerce_shape(value: object) -> Tuple[int, ...]:
    if isinstance(value, (list, tuple)):
        parts = []
        for item in value:
            if not isinstance(item, int):
                raise ValueError('memmap.shape values must be integers')
            parts.append(item)
        if not parts:
            raise ValueError('memmap.shape cannot be empty')
        return tuple(parts)
    if isinstance(value, str):
        raw = value.strip()
        if not raw:
            raise ValueError('memmap.shape cannot be empty')
        raw = raw.replace('x', ',')
        parts = [part.strip() for part in raw.split(',') if part.strip()]
        if not parts:
            raise ValueError('memmap.shape cannot be empty')
        shape = []
        for part in parts:
            try:
                dim = int(part)
            except ValueError as exc:
                raise ValueError('memmap.shape must be comma-separated integers') from exc
            shape.append(dim)
        return tuple(shape)
    raise TypeError('memmap.shape must be a string or sequence of ints')


def _normalize_layout(value: object) -> str:
    if value is None:
        return 'file'
    if not isinstance(value, str):
        raise TypeError('memmap.layout must be a string')
    normalized = value.strip().lower()
    if normalized not in _ALLOWED_LAYOUTS:
        raise ValueError('memmap.layout must be one of: file, dir')
    return normalized


def format_memmap_shape(shape: Sequence[int]) -> str:
    if not isinstance(shape, Sequence) or isinstance(shape, (str, bytes)):
        raise TypeError('shape must be a sequence of ints')
    values = []
    for dim in shape:
        if not isinstance(dim, int) or dim <= 0:
            raise ValueError('shape dimensions must be positive integers')
        values.append(str(dim))
    if not values:
        raise ValueError('shape cannot be empty')
    return ','.join(values)


def memmap_metadata(
    *,
    dtype: str,
    shape: Sequence[int],
    mode: Optional[str] = None,
    order: Optional[str] = None,
    offset: Optional[int] = None,
    layout: Optional[str] = None,
    manifest: Optional[str] = None,
    shard_rows: Optional[int] = None,
    files: Optional[Sequence[str]] = None,
) -> Mapping[str, object]:
    payload = {
        'memmap.dtype': normalize_non_empty_str(dtype, field='memmap.dtype'),
        'memmap.shape': format_memmap_shape(shape),
    }
    if mode is not None:
        payload['memmap.mode'] = normalize_non_empty_str(mode, field='memmap.mode')
    if order is not None:
        payload['memmap.order'] = normalize_non_empty_str(order, field='memmap.order')
    if offset is not None:
        if not isinstance(offset, int) or offset < 0:
            raise ValueError('memmap.offset must be a non-negative integer')
        payload['memmap.offset'] = offset
    if layout is not None:
        payload['memmap.layout'] = normalize_non_empty_str(layout, field='memmap.layout', lower=True)
    if manifest is not None:
        payload['memmap.manifest'] = normalize_non_empty_str(manifest, field='memmap.manifest')
    if shard_rows is not None:
        if not isinstance(shard_rows, int) or isinstance(shard_rows, bool) or shard_rows <= 0:
            raise ValueError('memmap.shard.rows must be a positive integer')
        payload['memmap.shard.rows'] = shard_rows
    if files is not None:
        if not isinstance(files, (list, tuple)):
            raise TypeError('memmap.files must be a list or tuple')
        names = []
        for name in files:
            names.append(normalize_non_empty_str(name, field='memmap.files'))
        payload['memmap.files'] = names
    return payload


def memmap_spec_from_metadata(
    metadata: Mapping[str, object],
    *,
    path_key: str,
    default_mode: str,
) -> MemmapSpec:
    if not isinstance(metadata, Mapping):
        raise TypeError('metadata must be a mapping')
    path = metadata.get(path_key)
    if not path:
        raise ValueError(f'{path_key} is required for memmap')
    dtype = metadata.get('memmap.dtype')
    if not dtype:
        raise ValueError('memmap.dtype is required for memmap')
    shape = metadata.get('memmap.shape')
    if shape is None:
        raise ValueError('memmap.shape is required for memmap')
    mode = metadata.get('memmap.mode') or default_mode
    order = metadata.get('memmap.order') or 'C'
    offset = metadata.get('memmap.offset') or 0
    shape_tuple = _coerce_shape(shape)
    return MemmapSpec(
        path=str(path),
        dtype=str(dtype),
        shape=shape_tuple,
        mode=str(mode),
        order=str(order),
        offset=int(offset),
    )


def memmap_dir_spec_from_metadata(
    metadata: Mapping[str, object],
    *,
    path_key: str,
    default_mode: str,
) -> MemmapDirSpec:
    if not isinstance(metadata, Mapping):
        raise TypeError('metadata must be a mapping')
    path = metadata.get(path_key)
    if not path:
        raise ValueError(f'{path_key} is required for memmap')
    dtype = metadata.get('memmap.dtype')
    if not dtype:
        raise ValueError('memmap.dtype is required for memmap')
    shape = metadata.get('memmap.shape')
    if shape is None:
        raise ValueError('memmap.shape is required for memmap')
    mode = metadata.get('memmap.mode') or default_mode
    order = metadata.get('memmap.order') or 'C'
    offset = metadata.get('memmap.offset') or 0
    manifest = metadata.get('memmap.manifest') or _DEFAULT_MANIFEST_NAME
    shard_rows = metadata.get('memmap.shard.rows')
    files = metadata.get('memmap.files')
    layout = _normalize_layout(metadata.get('memmap.layout'))
    if layout != 'dir':
        raise ValueError('memmap.layout must be dir for memmap directory')
    shape_tuple = _coerce_shape(shape)
    file_list = ()
    if files is not None:
        if not isinstance(files, (list, tuple)):
            raise TypeError('memmap.files must be a list or tuple')
        file_list = tuple(normalize_non_empty_str(name, field='memmap.files') for name in files)
    return MemmapDirSpec(
        path=str(path),
        dtype=str(dtype),
        shape=shape_tuple,
        mode=str(mode),
        order=str(order),
        offset=int(offset),
        manifest=str(manifest),
        shard_rows=int(shard_rows) if shard_rows is not None else None,
        files=file_list,
    )


def open_memmap(spec: MemmapSpec, *, module: Optional[Any] = None) -> Any:
    np = _require_numpy(module)
    return np.memmap(
        spec.path,
        mode=spec.mode,
        dtype=np.dtype(spec.dtype),
        shape=spec.shape,
        order=spec.order,
        offset=spec.offset,
    )


def _manifest_path(spec: MemmapDirSpec) -> Path:
    return Path(spec.path) / spec.manifest


def _load_manifest(path: Path) -> Mapping[str, object]:
    if not path.exists():
        raise FileNotFoundError('memmap manifest not found')
    return json.loads(path.read_text(encoding='utf-8'))


def _build_manifest(
    spec: MemmapDirSpec,
    files: Sequence[str],
    *,
    rows_total: Optional[int] = None,
) -> Mapping[str, object]:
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


def open_memmap_dir(spec: MemmapDirSpec, *, module: Optional[Any] = None) -> MemmapDir:
    np = _require_numpy(module)
    base_dir = Path(spec.path)
    files = list(spec.files)
    manifest = {}
    if not files:
        manifest = _load_manifest(_manifest_path(spec))
        files = list(manifest.get('files') or [])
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
    layout = _normalize_layout(metadata.get('memmap.layout'))
    if layout == 'dir':
        spec = memmap_dir_spec_from_metadata(metadata, path_key='source.path', default_mode='r')
        return open_memmap_dir(spec, module=module)
    spec = memmap_spec_from_metadata(metadata, path_key='source.path', default_mode='r')
    return open_memmap(spec, module=module)


def _shape_from_chunk(chunk: object) -> Tuple[int, ...]:
    if hasattr(chunk, 'shape'):
        shape = getattr(chunk, 'shape')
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
    if not isinstance(value, (list, tuple)):
        return False
    if not value:
        return False
    try:
        for item in value:
            if _shape_from_chunk(item) != spec.shape:
                return False
    except Exception:
        return False
    return True


def _resolve_chunks(data: object, spec: MemmapDirSpec) -> Sequence[object]:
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
                chunk = data[start:end]
            else:
                chunk = list(data)[start:end]
            chunks.append(chunk)
        return chunks
    return [data]


def write_memmap_sink(
    metadata: Mapping[str, object],
    data: object,
    *,
    module: Optional[Any] = None,
) -> object:
    layout = _normalize_layout(metadata.get('memmap.layout'))
    if layout == 'dir':
        spec = memmap_dir_spec_from_metadata(metadata, path_key='sink.path', default_mode='w+')
        np = _require_numpy(module)
        base_dir = Path(spec.path)
        base_dir.mkdir(parents=True, exist_ok=True)
        chunks = list(_resolve_chunks(data, spec))
        if not chunks:
            raise ValueError('memmap dir sink requires at least one chunk')
        files = list(spec.files) if spec.files else []
        if not files:
            files = [f'part-{index:04d}.dat' for index in range(len(chunks))]
        if len(files) != len(chunks):
            raise ValueError('memmap.files length must match chunk count')
        for chunk, filename in zip(chunks, files):
            chunk_shape = _shape_from_chunk(chunk)
            if chunk_shape != spec.shape:
                raise ValueError('memmap chunk shape must match memmap.shape')
            target = open_memmap(
                MemmapSpec(
                    path=str(base_dir / filename),
                    dtype=spec.dtype,
                    shape=spec.shape,
                    mode=spec.mode,
                    order=spec.order,
                    offset=spec.offset,
                ),
                module=np,
            )
            target[...] = chunk
            target.flush()
        rows_total = len(chunks) * spec.shape[0]
        manifest = _build_manifest(spec, files, rows_total=rows_total)
        _manifest_path(spec).write_text(json.dumps(manifest, indent=2), encoding='utf-8')
        return len(chunks) * spec.shape[0]
    spec = memmap_spec_from_metadata(metadata, path_key='sink.path', default_mode='w+')
    np = _require_numpy(module)
    target = open_memmap(spec, module=np)
    target[...] = data
    target.flush()
    try:
        return int(target.shape[0])
    except Exception:
        return data


def register_memmap_io(io_manager: object, *, module: Optional[Any] = None) -> None:
    register_source = getattr(io_manager, 'register_source', None)
    register_sink = getattr(io_manager, 'register_sink', None)
    if not callable(register_source) or not callable(register_sink):
        raise TypeError('io_manager must support register_source/register_sink')

    def _read(meta: Mapping[str, object]) -> Any:
        return read_memmap_source(meta, module=module)

    def _write(meta: Mapping[str, object], payload: object) -> object:
        return write_memmap_sink(meta, payload, module=module)

    register_source('memmap', _read)
    register_sink('memmap', _write)


def memmap_source_step(
    *,
    name: str,
    path: str,
    dtype: str,
    shape: Sequence[int],
    outputs: Optional[Sequence[str]] = None,
    mode: str = 'r',
    order: str = 'C',
    offset: int = 0,
    layout: Optional[str] = None,
    manifest: Optional[str] = None,
    shard_rows: Optional[int] = None,
    files: Optional[Sequence[str]] = None,
    metadata: Optional[Mapping[str, object]] = None,
) -> StepSpec:
    source = {
        'type': 'memmap',
        'path': path,
    }
    mem_meta = memmap_metadata(
        dtype=dtype,
        shape=shape,
        mode=mode,
        order=order,
        offset=offset,
        layout=layout,
        manifest=manifest,
        shard_rows=shard_rows,
        files=files,
    )
    merged = dict(mem_meta)
    if metadata:
        merged.update(metadata)
    return extract_step(
        name=name,
        source=source,
        outputs=outputs,
        metadata=merged,
    )


def memmap_sink_step(
    *,
    name: str,
    path: str,
    dtype: str,
    shape: Sequence[int],
    inputs: Optional[Sequence[str]] = None,
    mode: str = 'w+',
    order: str = 'C',
    offset: int = 0,
    layout: Optional[str] = None,
    manifest: Optional[str] = None,
    shard_rows: Optional[int] = None,
    files: Optional[Sequence[str]] = None,
    metadata: Optional[Mapping[str, object]] = None,
) -> StepSpec:
    sink = {
        'type': 'memmap',
        'path': path,
    }
    mem_meta = memmap_metadata(
        dtype=dtype,
        shape=shape,
        mode=mode,
        order=order,
        offset=offset,
        layout=layout,
        manifest=manifest,
        shard_rows=shard_rows,
        files=files,
    )
    merged = dict(mem_meta)
    if metadata:
        merged.update(metadata)
    return load_step(
        name=name,
        sink=sink,
        inputs=inputs,
        metadata=merged,
    )
