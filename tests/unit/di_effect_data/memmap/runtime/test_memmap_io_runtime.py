"""Tests for memmap runtime IO helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

from di_effect_core.exceptions.resolution.optional import DependencyError
from di_effect_core.optional.core import optional
from di_effect_core.optional.core import optional_available
from di_effect_data.io.runtime.manager import IOManager
from di_effect_data.memmap.runtime.io import open_memmap
from di_effect_data.memmap.runtime.io import open_memmap_dir
from di_effect_data.memmap.runtime.io import read_memmap_source
from di_effect_data.memmap.runtime.io import register_memmap_io
from di_effect_data.memmap.runtime.io import write_memmap_sink
from di_effect_data.memmap.spec.artifacts.directory import MemmapDir
from di_effect_data.memmap.spec.artifacts.file import MemmapSpec
from di_effect_data.memmap.spec.payload import memmap_dir_spec_from_metadata
from tests._json import write_json_mapping_file
from tests._namespace import TestNamespace

# ============================================================================
# Private Helpers
# ============================================================================


class _FakeArray:
    def __init__(self, data: list[float], shape: tuple[int, ...]) -> None:
        self._data = list(data)
        self.shape = tuple(shape)

    def reshape(self, shape: tuple[int, ...]) -> "_FakeArray":
        return _FakeArray(self._data, shape)

    def flatten(self) -> list[float]:
        return list(self._data)


class _FakeMemmap:
    def __init__(self, shape: tuple[int, ...]) -> None:
        self.shape = tuple(shape)
        size = 1
        for dim in self.shape:
            size *= dim
        self._data = [0.0 for _ in range(size)]

    def __setitem__(self, _key: object, value: object) -> None:
        self._data = _flatten_value(value)

    def flush(self) -> None:
        return None


class _FakeNumpy:
    def __init__(self) -> None:
        self._store: dict[str, _FakeMemmap] = {}

    def dtype(self, value: object) -> object:
        return value

    def arange(self, count: int, dtype: object | None = None) -> _FakeArray:
        del dtype
        values = [float(index) for index in range(int(count))]
        return _FakeArray(values, (int(count),))

    def sum(self, value: object) -> float:
        return sum(_flatten_value(value))

    def memmap(
        self,
        path: str,
        *,
        mode: str,
        dtype: object,
        shape: tuple[int, ...],
        order: str,
        offset: int,
    ) -> _FakeMemmap:
        del dtype
        del order
        del offset
        if mode in ("w+", "r+") or path not in self._store:
            self._store[path] = _FakeMemmap(shape)
        return self._store[path]


def _flatten_value(value: object) -> list[float]:
    if isinstance(value, _FakeArray):
        return value.flatten()
    if isinstance(value, _FakeMemmap):
        return list(value._data)
    if isinstance(value, (list, tuple)):
        return [float(item) for item in value]
    return [float(value)]


def require_numpy() -> object:
    numpy = optional("numpy")
    if optional_available(numpy):
        return numpy.require("numpy")
    return _FakeNumpy()


# ============================================================================
# Tests
# ============================================================================


def test_open_memmap_roundtrip(tmp_path: Path) -> None:
    np = require_numpy()
    shape = (2, 3)
    dtype = "float32"
    path = tmp_path / "demo.dat"
    data = np.arange(shape[0] * shape[1], dtype=dtype).reshape(shape)

    spec = MemmapSpec(path=str(path), dtype=dtype, shape=shape, mode="w+")
    mapped = open_memmap(spec, module=np)
    mapped[:] = data
    mapped.flush()

    reader = MemmapSpec(path=str(path), dtype=dtype, shape=shape, mode="r")
    loaded = open_memmap(reader, module=np)
    assert loaded.shape == shape
    assert float(np.sum(loaded)) == pytest.approx(float(np.sum(data)))


def test_memmap_io_manager_roundtrip(tmp_path: Path) -> None:
    np = require_numpy()
    manager = IOManager()
    register_memmap_io(manager, module=np)

    shape = (2, 3)
    dtype = "float32"
    path = tmp_path / "io.dat"
    data = np.arange(shape[0] * shape[1], dtype=dtype).reshape(shape)

    sink_meta = {
        "sink.type": "memmap",
        "sink.path": str(path),
        "memmap.dtype": dtype,
        "memmap.shape": "2,3",
    }
    written = manager.write(sink_meta, data)
    assert written == 2

    source_meta = {
        "source.type": "memmap",
        "source.path": str(path),
        "memmap.dtype": dtype,
        "memmap.shape": "2,3",
    }
    loaded = manager.read(source_meta)
    assert loaded.shape == shape
    assert float(np.sum(loaded)) == pytest.approx(float(np.sum(data)))


def test_memmap_helpers_end_to_end(tmp_path: Path) -> None:
    np = require_numpy()
    shape = (2, 2)
    dtype = "float32"
    path = tmp_path / "helpers.dat"
    data = np.arange(4, dtype=dtype).reshape(shape)

    sink_meta = {
        "sink.type": "memmap",
        "sink.path": str(path),
        "memmap.dtype": dtype,
        "memmap.shape": "2,2",
    }
    rows = write_memmap_sink(sink_meta, data, module=np)
    assert rows == 2

    source_meta = {
        "source.type": "memmap",
        "source.path": str(path),
        "memmap.dtype": dtype,
        "memmap.shape": "2,2",
    }
    loaded = read_memmap_source(source_meta, module=np)
    assert loaded.shape == shape
    assert float(np.sum(loaded)) == pytest.approx(float(np.sum(data)))


def test_memmap_dir_roundtrip(tmp_path: Path) -> None:
    np = require_numpy()
    base_dir = tmp_path / "memmap_dir"
    shape = (2, 3)
    dtype = "float32"
    chunk_a = np.arange(shape[0] * shape[1], dtype=dtype).reshape(shape)
    chunk_b = np.arange(shape[0] * shape[1], dtype=dtype).reshape(shape)

    sink_meta = {
        "sink.type": "memmap",
        "sink.path": str(base_dir),
        "memmap.dtype": dtype,
        "memmap.shape": "2,3",
        "memmap.layout": "dir",
        "memmap.manifest": "manifest.json",
        "memmap.files": ["part-0000.dat", "part-0001.dat"],
    }
    rows = write_memmap_sink(sink_meta, [chunk_a, chunk_b], module=np)
    assert rows == 4
    assert (base_dir / "manifest.json").exists()

    source_meta = {
        "source.type": "memmap",
        "source.path": str(base_dir),
        "memmap.dtype": dtype,
        "memmap.shape": "2,3",
        "memmap.layout": "dir",
        "memmap.manifest": "manifest.json",
    }
    loaded = read_memmap_source(source_meta, module=np)
    assert isinstance(loaded, MemmapDir)
    assert loaded.files == ("part-0000.dat", "part-0001.dat")
    assert loaded.arrays[0].shape == shape
    assert loaded.manifest["rows_total"] == 4
    assert loaded.manifest["shard_rows"] == 2


def test_memmap_dir_manifest_loads_when_files_missing(tmp_path: Path) -> None:
    np = require_numpy()
    base_dir = tmp_path / "memmap_dir"
    shape = (2, 2)
    dtype = "float32"
    data = np.arange(shape[0] * shape[1], dtype=dtype).reshape(shape)

    sink_meta = {
        "sink.type": "memmap",
        "sink.path": str(base_dir),
        "memmap.dtype": dtype,
        "memmap.shape": "2,2",
        "memmap.layout": "dir",
        "memmap.manifest": "manifest.json",
    }
    rows = write_memmap_sink(sink_meta, data, module=np)
    assert rows == 2

    source_meta = {
        "source.type": "memmap",
        "source.path": str(base_dir),
        "memmap.dtype": dtype,
        "memmap.shape": "2,2",
        "memmap.layout": "dir",
        "memmap.manifest": "manifest.json",
    }
    loaded = read_memmap_source(source_meta, module=np)
    assert loaded.files == ("part-0000.dat",)
    assert loaded.manifest["files"] == ["part-0000.dat"]


def test_memmap_dir_missing_manifest_raises(tmp_path: Path) -> None:
    np = require_numpy()
    meta = {
        "source.path": str(tmp_path / "memmap_dir"),
        "memmap.dtype": "float32",
        "memmap.shape": "2,2",
        "memmap.layout": "dir",
    }
    spec = memmap_dir_spec_from_metadata(meta, path_key="source.path", default_mode="r")
    with pytest.raises(FileNotFoundError):
        open_memmap_dir(spec, module=np)


@pytest.mark.parametrize(
    ("shape", "shard_rows", "data_shape", "message"),
    [
        ((2, 2), 3, (6, 2), r"memmap.shape\[0\] must equal memmap.shard.rows for dir layout"),
        ((2, 2), 2, (5, 2), "memmap shard_rows must divide total rows"),
    ],
)
def test_memmap_dir_shard_rows_validation(
    tmp_path: Path,
    shape: tuple[int, int],
    shard_rows: int,
    data_shape: tuple[int, int],
    message: str,
) -> None:
    np = require_numpy()
    base_dir = tmp_path / "memmap_dir"
    data = np.arange(data_shape[0] * data_shape[1], dtype="float32").reshape(data_shape)
    meta = {
        "sink.type": "memmap",
        "sink.path": str(base_dir),
        "memmap.dtype": "float32",
        "memmap.shape": "{},{}".format(*shape),
        "memmap.layout": "dir",
        "memmap.shard.rows": shard_rows,
    }
    with pytest.raises(ValueError, match=message):
        write_memmap_sink(meta, data, module=np)


def test_memmap_dir_files_length_mismatch(tmp_path: Path) -> None:
    np = require_numpy()
    base_dir = tmp_path / "memmap_dir"
    data = np.arange(4, dtype="float32").reshape((2, 2))
    meta = {
        "sink.type": "memmap",
        "sink.path": str(base_dir),
        "memmap.dtype": "float32",
        "memmap.shape": "2,2",
        "memmap.layout": "dir",
        "memmap.files": ["part-0000.dat", "part-0001.dat"],
    }
    with pytest.raises(ValueError, match="memmap.files length must match chunk count"):
        write_memmap_sink(meta, data, module=np)


def test_memmap_dir_chunk_shape_mismatch(tmp_path: Path) -> None:
    np = require_numpy()
    base_dir = tmp_path / "memmap_dir"
    chunk_a = np.arange(4, dtype="float32").reshape((2, 2))
    chunk_b = np.arange(6, dtype="float32").reshape((3, 2))
    meta = {
        "sink.type": "memmap",
        "sink.path": str(base_dir),
        "memmap.dtype": "float32",
        "memmap.shape": "2,2",
        "memmap.layout": "dir",
    }
    with pytest.raises(ValueError, match="memmap chunk shape must match memmap.shape"):
        write_memmap_sink(meta, [chunk_a, chunk_b], module=np)


def test_register_memmap_io_requires_manager() -> None:
    with pytest.raises(AttributeError):
        register_memmap_io(object())  # type: ignore[arg-type]


def test_require_numpy_missing_raises(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import di_effect_data.memmap.runtime.dependencies as memmap_runtime

    def _raise(*_args: object, **_kwargs: object) -> object:
        raise RuntimeError("missing")

    monkeypatch.setattr(memmap_runtime, "_NUMPY", TestNamespace(require=_raise))
    spec = MemmapSpec(path=str(tmp_path / "x.dat"), dtype="float32", shape=(1,))
    with pytest.raises(DependencyError):
        open_memmap(spec, module=None)


def test_write_memmap_sink_returns_payload_on_shape_error(tmp_path: Path) -> None:
    class _BrokenMemmap:
        def __setitem__(self, key: object, value: object) -> None:
            del key
            del value

        def flush(self) -> None:
            return None

        @property
        def shape(self) -> tuple[int, ...]:
            raise RuntimeError("bad shape")

    class _BrokenNumpy:
        def dtype(self, value: object) -> object:
            return value

        def memmap(self, *args: object, **kwargs: object) -> _BrokenMemmap:
            del args
            del kwargs
            return _BrokenMemmap()

    data = [1, 2, 3]
    meta = {
        "sink.type": "memmap",
        "sink.path": str(tmp_path / "fallback.dat"),
        "memmap.dtype": "float32",
        "memmap.shape": "3",
    }
    assert write_memmap_sink(meta, data, module=_BrokenNumpy()) == data


@pytest.mark.parametrize("payload_kind", ["rows", "chunks", "directory"])
def test_memmap_shards_roundtrip_and_directory_transfer(
    tmp_path: Path,
    payload_kind: str,
) -> None:
    np = require_numpy()
    data = list(range(6))
    base = tmp_path / "shards"
    sink = {
        "sink.path": str(base),
        "memmap.layout": "dir",
        "memmap.dtype": "float32",
        "memmap.shape": [2],
        "memmap.shard.rows": 2,
    }
    source = {**sink, "source.path": str(base), "source.type": "memmap"}
    if payload_kind == "directory":
        assert write_memmap_sink(sink, data, module=np) == 6
        payload = read_memmap_source(source, module=np)
        base = tmp_path / "transferred"
        sink["sink.path"] = str(base)
        source["source.path"] = str(base)
    else:
        payload = (
            [data[index : index + 2] for index in range(0, 6, 2)]
            if payload_kind == "chunks"
            else data
        )

    assert write_memmap_sink(sink, payload, module=np) == 6
    loaded = read_memmap_source(source, module=np)
    assert isinstance(loaded, MemmapDir)
    assert loaded.files == ("part-0000.dat", "part-0001.dat", "part-0002.dat")
    assert loaded.manifest["rows_total"] == 6
    assert loaded.manifest["shard_rows"] == 2
    assert [float(np.sum(array)) for array in loaded.arrays] == [1, 5, 9]


@pytest.mark.parametrize(
    ("files", "error", "message"),
    [
        ([], ValueError, "memmap directory requires manifest files"),
        ("part.dat", TypeError, "memmap manifest files must be a list or tuple"),
        ([1], TypeError, "memmap manifest files must be strings"),
    ],
)
def test_memmap_rejects_invalid_manifest_without_opening_payload(
    tmp_path: Path,
    files: object,
    error: type[Exception],
    message: str,
) -> None:
    write_json_mapping_file(tmp_path / "manifest.json", {"files": files})
    metadata = {
        "source.path": str(tmp_path),
        "memmap.layout": "dir",
        "memmap.manifest": "manifest.json",
        "memmap.dtype": "float32",
        "memmap.shape": [2, 2],
    }

    with pytest.raises(error, match=message):
        read_memmap_source(metadata, module=require_numpy())

    assert {path.name for path in tmp_path.iterdir()} == {"manifest.json"}


def test_memmap_explicit_files_need_no_manifest(tmp_path: Path) -> None:
    np = require_numpy()
    data = np.arange(4, dtype="float32").reshape((2, 2))
    spec = MemmapSpec(str(tmp_path / "explicit.dat"), "float32", (2, 2), mode="w+")
    mapped = open_memmap(spec, module=np)
    mapped[:] = data
    mapped.flush()
    metadata = {
        "source.path": str(tmp_path),
        "memmap.layout": "dir",
        "memmap.dtype": "float32",
        "memmap.shape": [2, 2],
        "memmap.files": ["explicit.dat"],
    }

    loaded = read_memmap_source(metadata, module=np)

    assert isinstance(loaded, MemmapDir)
    assert loaded.files == ("explicit.dat",)
    assert loaded.manifest["files"] == ["explicit.dat"]
    assert loaded.arrays[0].shape == (2, 2)
    assert float(np.sum(loaded.arrays[0])) == pytest.approx(float(np.sum(data)))
    assert not (tmp_path / "manifest.json").exists()


def test_memmap_manager_requires_both_registration_capabilities() -> None:
    registered = []
    manager = TestNamespace(register_source=lambda *args: registered.append(args))

    with pytest.raises(AttributeError, match="io_manager must support register_sink"):
        register_memmap_io(manager)

    assert registered == []
