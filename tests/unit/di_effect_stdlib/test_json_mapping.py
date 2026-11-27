"""Tests for stdlib JSON mapping helpers."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable
from collections.abc import Mapping
from pathlib import Path
from typing import cast

import pytest

from di_effect_stdlib.config.loaders.formats.json.dump import dump_json_mapping
from di_effect_stdlib.config.loaders.formats.json.load import load_json_mapping
from di_effect_stdlib.config.loaders.formats.json.load import load_optional_json_mapping
from di_effect_stdlib.config.loaders.formats.json.parse import parse_json_mapping
from di_effect_stdlib.config.loaders.formats.json.write import write_json_document
from di_effect_stdlib.config.loaders.formats.json.write import write_json_mapping
from tests._json import write_json_text_file

# ============================================================================
# Tests
# ============================================================================


def test_load_json_mapping_reads_top_level_object(tmp_path: Path) -> None:
    path = tmp_path / "config.json"
    path.write_text('{"meta": {"version": 1}}', encoding="utf-8")

    assert load_json_mapping(path) == {"meta": {"version": 1}}


def test_parse_json_mapping_reads_top_level_object() -> None:
    assert parse_json_mapping('{"meta": {"version": 1}}') == {"meta": {"version": 1}}


def test_load_json_mapping_rejects_utf8_bom_by_default(tmp_path: Path) -> None:
    path = tmp_path / "config.json"
    path.write_text('\ufeff{"meta": {"version": 1}}', encoding="utf-8")

    with pytest.raises(ValueError):
        load_json_mapping(path)


def test_load_optional_json_mapping_returns_empty_when_missing(tmp_path: Path) -> None:
    assert load_optional_json_mapping(tmp_path / "missing.json") == {}


def test_load_optional_json_mapping_rejects_utf8_bom_by_default(tmp_path: Path) -> None:
    path = tmp_path / "config.json"
    path.write_text('\ufeff{"meta": {"version": 1}}', encoding="utf-8")

    with pytest.raises(ValueError):
        load_optional_json_mapping(path)


def test_load_json_mapping_supports_decode_error_strategy(tmp_path: Path) -> None:
    path = tmp_path / "config.json"
    path.write_bytes(b'{"meta": {"label": "' + b"\xff" + b'"}}')

    result = load_json_mapping(path, errors="replace")

    assert result == {"meta": {"label": "\ufffd"}}


def test_load_json_mapping_rejects_non_mapping_payload(tmp_path: Path) -> None:
    path = tmp_path / "config.json"
    path.write_text("[1, 2, 3]", encoding="utf-8")

    with pytest.raises(TypeError, match="top-level object"):
        load_json_mapping(path)


def test_load_json_mapping_raises_value_error_for_invalid_json(tmp_path: Path) -> None:
    path = tmp_path / "config.json"
    write_json_text_file(path, "{bad json")

    with pytest.raises(ValueError):
        load_json_mapping(path)


def test_load_json_mapping_raises_os_error_for_missing_path(tmp_path: Path) -> None:
    with pytest.raises(OSError):
        load_json_mapping(tmp_path / "missing.json")


def test_dump_json_mapping_sorts_keys_by_default() -> None:
    assert dump_json_mapping({"b": 2, "a": 1}) == '{\n  "a": 1,\n  "b": 2\n}'


def test_write_json_mapping_writes_trailing_newline(tmp_path: Path) -> None:
    path = tmp_path / "config.json"

    write_json_mapping(path, {"meta": {"version": 1}})

    assert path.read_text(encoding="utf-8") == '{\n  "meta": {\n    "version": 1\n  }\n}\n'


def test_write_json_mapping_supports_exclusive_create_mode(tmp_path: Path) -> None:
    path = tmp_path / "config.json"

    write_json_mapping(path, {"meta": 1}, mode="x")

    with pytest.raises(FileExistsError):
        write_json_mapping(path, {"meta": 2}, mode="x")


def test_dump_json_mapping_supports_default_encoder() -> None:
    assert dump_json_mapping({"path": Path("demo.txt")}, default=str) == (
        '{\n  "path": "demo.txt"\n}'
    )


@pytest.mark.parametrize("writer", [write_json_document, write_json_mapping])
@pytest.mark.parametrize(
    ("mode", "preimage"),
    [
        ("w", None),
        ("w", b'{"retained": true}\n'),
        ("a", None),
        ("a", b'{"retained": true}\n'),
        ("x", None),
    ],
)
@pytest.mark.parametrize("failure", ["payload", "encoder"])
def test_json_render_failure_preserves_target_custody(
    tmp_path: Path, writer: Callable[..., None], preimage: bytes | None, mode: str, failure: str
) -> None:
    path = tmp_path / "state" / "record.json"
    if preimage is not None:
        path.parent.mkdir()
        path.write_bytes(preimage)
        path.chmod(0o640)
    before = (
        (path.read_bytes(), path.stat().st_mode, path.stat().st_ino, path.stat().st_mtime_ns)
        if path.exists()
        else None
    )

    def reject(value: object) -> object:
        raise ValueError("Encoder refused the payload")

    options = {"default": reject} if failure == "encoder" else {}
    with pytest.raises((TypeError, ValueError)):
        writer(path, {"unencodable": object()}, mode=mode, ensure_parent=True, **options)
    after = (
        (path.read_bytes(), path.stat().st_mode, path.stat().st_ino, path.stat().st_mtime_ns)
        if path.exists()
        else None
    )
    assert after == before
    assert path.parent.exists() is (preimage is not None)


@pytest.mark.parametrize("preimage", [None, b'{"retained": true}\n'])
def test_json_mapping_shape_refusal_preserves_target(
    tmp_path: Path, preimage: bytes | None
) -> None:
    path = tmp_path / "record.json"
    if preimage is not None:
        path.write_bytes(preimage)
    with pytest.raises(TypeError, match="top-level object"):
        write_json_mapping(path, cast("Mapping[str, object]", []), ensure_parent=True)
    assert (path.read_bytes() if path.exists() else None) == preimage
