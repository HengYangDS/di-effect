"""Memmap helpers for data-platform IO and low-code pipelines."""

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
    'MemmapSpec',
    'format_memmap_shape',
    'memmap_metadata',
    'memmap_spec_from_metadata',
    'memmap_source_step',
    'memmap_sink_step',
    'open_memmap',
    'read_memmap_source',
    'register_memmap_io',
    'write_memmap_sink',
]

NUMPY = optional('numpy')

_ALLOWED_MODES = ('r', 'r+', 'w+', 'c')
_ALLOWED_ORDERS = ('C', 'F')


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


def read_memmap_source(
    metadata: Mapping[str, object],
    *,
    module: Optional[Any] = None,
) -> Any:
    spec = memmap_spec_from_metadata(metadata, path_key='source.path', default_mode='r')
    return open_memmap(spec, module=module)


def write_memmap_sink(
    metadata: Mapping[str, object],
    data: object,
    *,
    module: Optional[Any] = None,
) -> object:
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
    metadata: Optional[Mapping[str, object]] = None,
) -> StepSpec:
    source = {
        'type': 'memmap',
        'path': path,
    }
    mem_meta = memmap_metadata(dtype=dtype, shape=shape, mode=mode, order=order, offset=offset)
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
    metadata: Optional[Mapping[str, object]] = None,
) -> StepSpec:
    sink = {
        'type': 'memmap',
        'path': path,
    }
    mem_meta = memmap_metadata(dtype=dtype, shape=shape, mode=mode, order=order, offset=offset)
    merged = dict(mem_meta)
    if metadata:
        merged.update(metadata)
    return load_step(
        name=name,
        sink=sink,
        inputs=inputs,
        metadata=merged,
    )
