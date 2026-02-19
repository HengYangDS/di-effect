"""Tests for di_effect_data.memmap helpers."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_core.exceptions.optional import DependencyError
from di_effect_core.optional.core import optional
from di_effect_core.optional.core import optional_available
from di_effect_data.io_runtime import IOManager
from di_effect_data.memmap.io import open_memmap
from di_effect_data.memmap.io import open_memmap_dir
from di_effect_data.memmap.io import read_memmap_source
from di_effect_data.memmap.io import register_memmap_io
from di_effect_data.memmap.io import write_memmap_sink
from di_effect_data.memmap.spec import MemmapDir
from di_effect_data.memmap.spec import MemmapDirSpec
from di_effect_data.memmap.spec import MemmapSpec
from di_effect_data.memmap.spec import format_memmap_shape
from di_effect_data.memmap.spec import memmap_dir_spec_from_metadata
from di_effect_data.memmap.spec import memmap_metadata
from di_effect_data.memmap.spec import memmap_spec_from_metadata
from di_effect_data.memmap.steps import memmap_sink_step
from di_effect_data.memmap.steps import memmap_source_step

# ============================================================================
# Helpers
# ============================================================================


class _FakeArray:
    def __init__(self, data, shape):
        self._data = list(data)
        self.shape = tuple(shape)

    def reshape(self, shape):
        return _FakeArray(self._data, shape)

    def flatten(self):
        return list(self._data)


class _FakeMemmap:
    def __init__(self, shape):
        self.shape = tuple(shape)
        size = 1
        for dim in self.shape:
            size *= dim
        self._data = [0.0 for _ in range(size)]

    def __setitem__(self, _key, value):
        self._data = _flatten_value(value)

    def flush(self):
        return None


class _FakeNumpy:
    def __init__(self):
        self._store = {}

    def dtype(self, value):
        return value

    def arange(self, count, dtype=None):
        _ = dtype
        values = [float(i) for i in range(int(count))]
        return _FakeArray(values, (int(count),))

    def sum(self, value):
        return sum(_flatten_value(value))

    def memmap(self, path, *, mode, dtype, shape, order, offset):
        _ = dtype
        _ = order
        _ = offset
        if mode in ('w+', 'r+') or path not in self._store:
            self._store[path] = _FakeMemmap(shape)
        return self._store[path]


def _flatten_value(value):
    """Internal helper for flatten value."""
    if isinstance(value, _FakeArray):
        return value.flatten()
    if isinstance(value, _FakeMemmap):
        return list(value._data)
    if isinstance(value, (list, tuple)):
        flat = []
        for item in value:
            flat.append(float(item))
        return flat
    return [float(value)]


def _require_numpy():
    """Internal helper for require numpy."""
    numpy = optional('numpy')
    if optional_available(numpy):
        return numpy.require('numpy')
    return _FakeNumpy()


# ============================================================================
# Tests
# ============================================================================


def test_format_memmap_shape():
    assert format_memmap_shape((2, 3)) == '2,3'
    assert format_memmap_shape([4, 5, 6]) == '4,5,6'
    with pytest.raises(TypeError):
        format_memmap_shape('2,3')
    with pytest.raises(ValueError):
        format_memmap_shape([])
    with pytest.raises(ValueError):
        format_memmap_shape([0, 1])


def test_memmap_metadata_payload():
    payload = memmap_metadata(dtype='float32', shape=(2, 3), mode='r', order='C', offset=0)
    assert payload['memmap.dtype'] == 'float32'
    assert payload['memmap.shape'] == '2,3'
    assert payload['memmap.mode'] == 'r'
    assert payload['memmap.order'] == 'C'
    assert payload['memmap.offset'] == 0


def test_memmap_metadata_dir_layout_payload():
    payload = memmap_metadata(
        dtype='float32',
        shape=(2, 3),
        layout='dir',
        manifest='manifest.json',
        shard_rows=2,
        files=('part-0000.dat', 'part-0001.dat'),
    )
    assert payload['memmap.layout'] == 'dir'
    assert payload['memmap.manifest'] == 'manifest.json'
    assert payload['memmap.shard.rows'] == 2
    assert payload['memmap.files'] == ['part-0000.dat', 'part-0001.dat']


def test_memmap_metadata_without_optional_fields():
    payload = memmap_metadata(dtype='float32', shape=(2, 3))
    assert 'memmap.mode' not in payload
    assert 'memmap.order' not in payload
    assert 'memmap.offset' not in payload


def test_memmap_spec_from_metadata():
    meta = {
        'source.path': '/tmp/demo.dat',
        'memmap.dtype': 'float32',
        'memmap.shape': [2, 3],
        'memmap.mode': 'r',
        'memmap.order': 'F',
        'memmap.offset': 0,
    }
    spec = memmap_spec_from_metadata(meta, path_key='source.path', default_mode='r')
    assert isinstance(spec, MemmapSpec)
    assert spec.path == '/tmp/demo.dat'
    assert spec.dtype == 'float32'
    assert spec.shape == (2, 3)
    assert spec.mode == 'r'
    assert spec.order == 'F'
    assert spec.offset == 0


def test_memmap_dir_spec_from_metadata():
    meta = {
        'source.path': '/tmp/demo_dir',
        'memmap.dtype': 'float32',
        'memmap.shape': [2, 3],
        'memmap.layout': 'dir',
        'memmap.manifest': 'manifest.json',
        'memmap.shard.rows': 2,
        'memmap.files': ['part-0000.dat', 'part-0001.dat'],
    }
    spec = memmap_dir_spec_from_metadata(meta, path_key='source.path', default_mode='r')
    assert isinstance(spec, MemmapDirSpec)
    assert spec.path == '/tmp/demo_dir'
    assert spec.manifest == 'manifest.json'
    assert spec.shard_rows == 2
    assert spec.files == ('part-0000.dat', 'part-0001.dat')


def test_memmap_spec_from_metadata_shape_string():
    meta = {
        'source.path': '/tmp/demo.dat',
        'memmap.dtype': 'float32',
        'memmap.shape': '2x3',
    }
    spec = memmap_spec_from_metadata(meta, path_key='source.path', default_mode='r')
    assert spec.shape == (2, 3)


def test_memmap_spec_from_metadata_missing_fields():
    with pytest.raises(ValueError):
        memmap_spec_from_metadata({}, path_key='source.path', default_mode='r')
    with pytest.raises(ValueError):
        memmap_spec_from_metadata(
            {'source.path': '/tmp/x'}, path_key='source.path', default_mode='r'
        )
    with pytest.raises(ValueError):
        memmap_spec_from_metadata(
            {'source.path': '/tmp/x', 'memmap.dtype': 'float32'},
            path_key='source.path',
            default_mode='r',
        )


def test_memmap_spec_from_metadata_invalid_shape():
    with pytest.raises(TypeError):
        memmap_spec_from_metadata(
            {'source.path': '/tmp/x', 'memmap.dtype': 'float32', 'memmap.shape': 1},
            path_key='source.path',
            default_mode='r',
        )
    with pytest.raises(ValueError):
        memmap_spec_from_metadata(
            {'source.path': '/tmp/x', 'memmap.dtype': 'float32', 'memmap.shape': '1,a'},
            path_key='source.path',
            default_mode='r',
        )
    with pytest.raises(ValueError):
        memmap_spec_from_metadata(
            {'source.path': '/tmp/x', 'memmap.dtype': 'float32', 'memmap.shape': [1, 'a']},
            path_key='source.path',
            default_mode='r',
        )
    with pytest.raises(ValueError):
        memmap_spec_from_metadata(
            {'source.path': '/tmp/x', 'memmap.dtype': 'float32', 'memmap.shape': []},
            path_key='source.path',
            default_mode='r',
        )
    with pytest.raises(ValueError):
        memmap_spec_from_metadata(
            {'source.path': '/tmp/x', 'memmap.dtype': 'float32', 'memmap.shape': ' '},
            path_key='source.path',
            default_mode='r',
        )
    with pytest.raises(ValueError):
        memmap_spec_from_metadata(
            {'source.path': '/tmp/x', 'memmap.dtype': 'float32', 'memmap.shape': 'x'},
            path_key='source.path',
            default_mode='r',
        )


def test_memmap_spec_from_metadata_requires_mapping():
    with pytest.raises(TypeError):
        memmap_spec_from_metadata('bad', path_key='source.path', default_mode='r')  # type: ignore[arg-type]


def test_open_memmap_roundtrip(tmp_path):
    np = _require_numpy()
    shape = (2, 3)
    dtype = 'float32'
    path = tmp_path / 'demo.dat'
    data = np.arange(shape[0] * shape[1], dtype=dtype).reshape(shape)

    spec = MemmapSpec(path=str(path), dtype=dtype, shape=shape, mode='w+')
    mapped = open_memmap(spec, module=np)
    mapped[:] = data
    mapped.flush()

    reader = MemmapSpec(path=str(path), dtype=dtype, shape=shape, mode='r')
    loaded = open_memmap(reader, module=np)
    assert loaded.shape == shape
    assert float(np.sum(loaded)) == pytest.approx(float(np.sum(data)))


def test_memmap_spec_validation_errors():
    with pytest.raises(ValueError):
        MemmapSpec(path='/tmp/demo.dat', dtype='float32', shape=())
    with pytest.raises(ValueError):
        MemmapSpec(path='/tmp/demo.dat', dtype='float32', shape=(-1,))
    with pytest.raises(ValueError):
        MemmapSpec(path='/tmp/demo.dat', dtype='float32', shape=(1,), mode='bad')
    with pytest.raises(ValueError):
        MemmapSpec(path='/tmp/demo.dat', dtype='float32', shape=(1,), order='Z')
    with pytest.raises(ValueError):
        MemmapSpec(path='/tmp/demo.dat', dtype='float32', shape=(1,), offset=-1)


def test_memmap_io_manager_roundtrip(tmp_path):
    np = _require_numpy()
    manager = IOManager()
    register_memmap_io(manager, module=np)

    shape = (2, 3)
    dtype = 'float32'
    path = tmp_path / 'io.dat'
    data = np.arange(shape[0] * shape[1], dtype=dtype).reshape(shape)

    sink_meta = {
        'sink.type': 'memmap',
        'sink.path': str(path),
        'memmap.dtype': dtype,
        'memmap.shape': '2,3',
    }
    written = manager.write(sink_meta, data)
    assert written == 2

    source_meta = {
        'source.type': 'memmap',
        'source.path': str(path),
        'memmap.dtype': dtype,
        'memmap.shape': '2,3',
    }
    loaded = manager.read(source_meta)
    assert loaded.shape == shape
    assert float(np.sum(loaded)) == pytest.approx(float(np.sum(data)))


def test_memmap_helpers_end_to_end(tmp_path):
    np = _require_numpy()
    shape = (2, 2)
    dtype = 'float32'
    path = tmp_path / 'helpers.dat'
    data = np.arange(4, dtype=dtype).reshape(shape)

    sink_meta = {
        'sink.type': 'memmap',
        'sink.path': str(path),
        'memmap.dtype': dtype,
        'memmap.shape': '2,2',
    }
    rows = write_memmap_sink(sink_meta, data, module=np)
    assert rows == 2

    source_meta = {
        'source.type': 'memmap',
        'source.path': str(path),
        'memmap.dtype': dtype,
        'memmap.shape': '2,2',
    }
    loaded = read_memmap_source(source_meta, module=np)
    assert loaded.shape == shape
    assert float(np.sum(loaded)) == pytest.approx(float(np.sum(data)))


def test_memmap_dir_roundtrip(tmp_path):
    np = _require_numpy()
    base_dir = tmp_path / 'memmap_dir'
    shape = (2, 3)
    dtype = 'float32'
    chunk_a = np.arange(shape[0] * shape[1], dtype=dtype).reshape(shape)
    chunk_b = np.arange(shape[0] * shape[1], dtype=dtype).reshape(shape)

    sink_meta = {
        'sink.type': 'memmap',
        'sink.path': str(base_dir),
        'memmap.dtype': dtype,
        'memmap.shape': '2,3',
        'memmap.layout': 'dir',
        'memmap.manifest': 'manifest.json',
        'memmap.files': ['part-0000.dat', 'part-0001.dat'],
    }
    rows = write_memmap_sink(sink_meta, [chunk_a, chunk_b], module=np)
    assert rows == 4
    assert (base_dir / 'manifest.json').exists()

    source_meta = {
        'source.type': 'memmap',
        'source.path': str(base_dir),
        'memmap.dtype': dtype,
        'memmap.shape': '2,3',
        'memmap.layout': 'dir',
        'memmap.manifest': 'manifest.json',
    }
    loaded = read_memmap_source(source_meta, module=np)
    assert isinstance(loaded, MemmapDir)
    assert loaded.files == ('part-0000.dat', 'part-0001.dat')
    assert loaded.arrays[0].shape == shape
    assert loaded.manifest['rows_total'] == 4
    assert loaded.manifest['shard_rows'] == 2


def test_memmap_dir_manifest_loads_when_files_missing(tmp_path):
    np = _require_numpy()
    base_dir = tmp_path / 'memmap_dir'
    shape = (2, 2)
    dtype = 'float32'
    data = np.arange(shape[0] * shape[1], dtype=dtype).reshape(shape)

    sink_meta = {
        'sink.type': 'memmap',
        'sink.path': str(base_dir),
        'memmap.dtype': dtype,
        'memmap.shape': '2,2',
        'memmap.layout': 'dir',
        'memmap.manifest': 'manifest.json',
    }
    rows = write_memmap_sink(sink_meta, data, module=np)
    assert rows == 2

    source_meta = {
        'source.type': 'memmap',
        'source.path': str(base_dir),
        'memmap.dtype': dtype,
        'memmap.shape': '2,2',
        'memmap.layout': 'dir',
        'memmap.manifest': 'manifest.json',
    }
    loaded = read_memmap_source(source_meta, module=np)
    assert loaded.files == ('part-0000.dat',)
    assert loaded.manifest['files'] == ['part-0000.dat']


def test_memmap_dir_missing_manifest_raises(tmp_path):
    np = _require_numpy()
    meta = {
        'source.path': str(tmp_path / 'memmap_dir'),
        'memmap.dtype': 'float32',
        'memmap.shape': '2,2',
        'memmap.layout': 'dir',
    }
    spec = memmap_dir_spec_from_metadata(meta, path_key='source.path', default_mode='r')
    with pytest.raises(FileNotFoundError):
        open_memmap_dir(spec, module=np)


def test_memmap_dir_spec_rejects_non_dir_layout():
    meta = {
        'source.path': '/tmp/demo_dir',
        'memmap.dtype': 'float32',
        'memmap.shape': [2, 2],
        'memmap.layout': 'file',
    }
    with pytest.raises(ValueError):
        memmap_dir_spec_from_metadata(meta, path_key='source.path', default_mode='r')


@pytest.mark.parametrize(
    ('shape', 'shard_rows', 'data_shape', 'message'),
    [
        ((2, 2), 3, (6, 2), r'memmap.shape\[0\] must equal memmap.shard.rows for dir layout'),
        ((2, 2), 2, (5, 2), 'memmap shard_rows must divide total rows'),
    ],
)
def test_memmap_dir_shard_rows_validation(tmp_path, shape, shard_rows, data_shape, message):
    np = _require_numpy()
    base_dir = tmp_path / 'memmap_dir'
    data = np.arange(data_shape[0] * data_shape[1], dtype='float32').reshape(data_shape)
    meta = {
        'sink.type': 'memmap',
        'sink.path': str(base_dir),
        'memmap.dtype': 'float32',
        'memmap.shape': '{},{}'.format(*shape),
        'memmap.layout': 'dir',
        'memmap.shard.rows': shard_rows,
    }
    with pytest.raises(ValueError, match=message):
        write_memmap_sink(meta, data, module=np)


def test_memmap_dir_files_length_mismatch(tmp_path):
    np = _require_numpy()
    base_dir = tmp_path / 'memmap_dir'
    data = np.arange(4, dtype='float32').reshape((2, 2))
    meta = {
        'sink.type': 'memmap',
        'sink.path': str(base_dir),
        'memmap.dtype': 'float32',
        'memmap.shape': '2,2',
        'memmap.layout': 'dir',
        'memmap.files': ['part-0000.dat', 'part-0001.dat'],
    }
    with pytest.raises(ValueError, match='memmap.files length must match chunk count'):
        write_memmap_sink(meta, data, module=np)


def test_memmap_dir_chunk_shape_mismatch(tmp_path):
    np = _require_numpy()
    base_dir = tmp_path / 'memmap_dir'
    chunk_a = np.arange(4, dtype='float32').reshape((2, 2))
    chunk_b = np.arange(6, dtype='float32').reshape((3, 2))
    meta = {
        'sink.type': 'memmap',
        'sink.path': str(base_dir),
        'memmap.dtype': 'float32',
        'memmap.shape': '2,2',
        'memmap.layout': 'dir',
    }
    with pytest.raises(ValueError, match='memmap chunk shape must match memmap.shape'):
        write_memmap_sink(meta, [chunk_a, chunk_b], module=np)


def test_memmap_steps_with_extra_metadata():
    source = memmap_source_step(
        name='source',
        path='/tmp/source.dat',
        dtype='float32',
        shape=(2, 2),
        metadata={'x': 1},
    )
    assert source.metadata['x'] == 1

    sink = memmap_sink_step(
        name='sink',
        path='/tmp/sink.dat',
        dtype='float32',
        shape=(2, 2),
        metadata={'y': 2},
    )
    assert sink.metadata['y'] == 2


def test_memmap_metadata_invalid_offset():
    with pytest.raises(ValueError):
        memmap_metadata(dtype='float32', shape=(2, 3), offset=-1)


def test_register_memmap_io_requires_manager():
    with pytest.raises(TypeError):
        register_memmap_io(object())


def test_require_numpy_missing_raises(tmp_path, monkeypatch):
    from di_effect_data.memmap import runtime as memmap_runtime

    def _raise(*args, **kwargs):
        raise RuntimeError('missing')

    monkeypatch.setattr(memmap_runtime._NUMPY, 'require', _raise)
    spec = MemmapSpec(path=str(tmp_path / 'x.dat'), dtype='float32', shape=(1,))
    with pytest.raises(DependencyError):
        open_memmap(spec, module=None)


def test_write_memmap_sink_returns_payload_on_shape_error(tmp_path):
    class _FakeMemmap:
        def __setitem__(self, key, value):
            return None

        def flush(self):
            return None

        @property
        def shape(self):
            raise RuntimeError('bad shape')

    class _FakeNumpy:
        def dtype(self, value):
            return value

        def memmap(self, *args, **kwargs):
            return _FakeMemmap()

    data = [1, 2, 3]
    meta = {
        'sink.type': 'memmap',
        'sink.path': str(tmp_path / 'fallback.dat'),
        'memmap.dtype': 'float32',
        'memmap.shape': '3',
    }
    assert write_memmap_sink(meta, data, module=_FakeNumpy()) == data
