"""Tests for memmap metadata payload helpers."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_data.memmap.spec.artifacts.directory import MemmapDirSpec
from di_effect_data.memmap.spec.artifacts.file import MemmapSpec
from di_effect_data.memmap.spec.payload import build_memmap_metadata
from di_effect_data.memmap.spec.payload import memmap_dir_spec_from_metadata
from di_effect_data.memmap.spec.payload import memmap_spec_from_metadata

# ============================================================================
# Tests
# ============================================================================


def test_build_memmap_metadata_payload() -> None:
    payload = build_memmap_metadata(dtype="float32", shape=(2, 3), mode="r", order="C", offset=0)
    assert payload["memmap.dtype"] == "float32"
    assert payload["memmap.shape"] == "2,3"
    assert payload["memmap.mode"] == "r"
    assert payload["memmap.order"] == "C"
    assert payload["memmap.offset"] == 0


def test_build_memmap_metadata_dir_layout_payload() -> None:
    payload = build_memmap_metadata(
        dtype="float32",
        shape=(2, 3),
        layout="dir",
        manifest="manifest.json",
        shard_rows=2,
        files=("part-0000.dat", "part-0001.dat"),
    )
    assert payload["memmap.layout"] == "dir"
    assert payload["memmap.manifest"] == "manifest.json"
    assert payload["memmap.shard.rows"] == 2
    assert payload["memmap.files"] == ["part-0000.dat", "part-0001.dat"]


def test_build_memmap_metadata_without_optional_fields() -> None:
    payload = build_memmap_metadata(dtype="float32", shape=(2, 3))
    assert "memmap.mode" not in payload
    assert "memmap.order" not in payload
    assert "memmap.offset" not in payload


def test_build_memmap_metadata_invalid_offset() -> None:
    with pytest.raises(ValueError):
        build_memmap_metadata(dtype="float32", shape=(2, 3), offset=-1)


def test_memmap_spec_from_metadata() -> None:
    meta = {
        "source.path": "/tmp/demo.dat",
        "memmap.dtype": "float32",
        "memmap.shape": [2, 3],
        "memmap.mode": "r",
        "memmap.order": "F",
        "memmap.offset": 0,
    }
    spec = memmap_spec_from_metadata(meta, path_key="source.path", default_mode="r")
    assert isinstance(spec, MemmapSpec)
    assert spec.path == "/tmp/demo.dat"
    assert spec.dtype == "float32"
    assert spec.shape == (2, 3)
    assert spec.mode == "r"
    assert spec.order == "F"
    assert spec.offset == 0


def test_memmap_dir_spec_from_metadata() -> None:
    meta = {
        "source.path": "/tmp/demo_dir",
        "memmap.dtype": "float32",
        "memmap.shape": [2, 3],
        "memmap.layout": "dir",
        "memmap.manifest": "manifest.json",
        "memmap.shard.rows": 2,
        "memmap.files": ["part-0000.dat", "part-0001.dat"],
    }
    spec = memmap_dir_spec_from_metadata(meta, path_key="source.path", default_mode="r")
    assert isinstance(spec, MemmapDirSpec)
    assert spec.path == "/tmp/demo_dir"
    assert spec.manifest == "manifest.json"
    assert spec.shard_rows == 2
    assert spec.files == ("part-0000.dat", "part-0001.dat")


def test_memmap_spec_from_metadata_shape_string() -> None:
    meta = {
        "source.path": "/tmp/demo.dat",
        "memmap.dtype": "float32",
        "memmap.shape": "2x3",
    }
    spec = memmap_spec_from_metadata(meta, path_key="source.path", default_mode="r")
    assert spec.shape == (2, 3)


def test_memmap_spec_from_metadata_missing_fields() -> None:
    with pytest.raises(ValueError):
        memmap_spec_from_metadata({}, path_key="source.path", default_mode="r")
    with pytest.raises(ValueError):
        memmap_spec_from_metadata(
            {"source.path": "/tmp/x"},
            path_key="source.path",
            default_mode="r",
        )
    with pytest.raises(ValueError):
        memmap_spec_from_metadata(
            {"source.path": "/tmp/x", "memmap.dtype": "float32"},
            path_key="source.path",
            default_mode="r",
        )


def test_memmap_spec_from_metadata_invalid_shape() -> None:
    with pytest.raises(TypeError):
        memmap_spec_from_metadata(
            {"source.path": "/tmp/x", "memmap.dtype": "float32", "memmap.shape": 1},
            path_key="source.path",
            default_mode="r",
        )
    with pytest.raises(ValueError):
        memmap_spec_from_metadata(
            {"source.path": "/tmp/x", "memmap.dtype": "float32", "memmap.shape": "1,a"},
            path_key="source.path",
            default_mode="r",
        )
    with pytest.raises(ValueError):
        memmap_spec_from_metadata(
            {"source.path": "/tmp/x", "memmap.dtype": "float32", "memmap.shape": [1, "a"]},
            path_key="source.path",
            default_mode="r",
        )
    with pytest.raises(ValueError):
        memmap_spec_from_metadata(
            {"source.path": "/tmp/x", "memmap.dtype": "float32", "memmap.shape": []},
            path_key="source.path",
            default_mode="r",
        )
    with pytest.raises(ValueError):
        memmap_spec_from_metadata(
            {"source.path": "/tmp/x", "memmap.dtype": "float32", "memmap.shape": " "},
            path_key="source.path",
            default_mode="r",
        )
    with pytest.raises(ValueError):
        memmap_spec_from_metadata(
            {"source.path": "/tmp/x", "memmap.dtype": "float32", "memmap.shape": "x"},
            path_key="source.path",
            default_mode="r",
        )


def test_memmap_spec_from_metadata_requires_mapping() -> None:
    with pytest.raises(TypeError):
        memmap_spec_from_metadata("bad", path_key="source.path", default_mode="r")  # type: ignore[arg-type]


def test_memmap_dir_spec_rejects_non_dir_layout() -> None:
    meta = {
        "source.path": "/tmp/demo_dir",
        "memmap.dtype": "float32",
        "memmap.shape": [2, 2],
        "memmap.layout": "file",
    }
    with pytest.raises(ValueError):
        memmap_dir_spec_from_metadata(meta, path_key="source.path", default_mode="r")
