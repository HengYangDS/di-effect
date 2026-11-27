"""Tests for stdlib text IO helpers."""

# ============================================================================
# Imports
# ============================================================================

import io
from pathlib import Path
from typing import NoReturn

import pytest

import di_effect_stdlib.io.text as text_io
import di_effect_stdlib.io.windows_paths as windows_paths

# ============================================================================
# Tests
# ============================================================================


def test_read_text_and_write_text(tmp_path: Path) -> None:
    path = tmp_path / "note.txt"
    text_io.write_text(path, "hello", ensure_parent=True)
    assert text_io.read_text(path) == "hello"


def test_read_text_optional(tmp_path: Path) -> None:
    missing = tmp_path / "missing.txt"
    assert text_io.read_text_optional(missing, default="fallback") == "fallback"


def test_write_text_creates_parent(tmp_path: Path) -> None:
    nested = tmp_path / "a" / "b" / "c.txt"
    text_io.write_text(nested, "data", ensure_parent=True)
    assert nested.read_text(encoding="utf-8") == "data"


def test_read_text_with_errors(tmp_path: Path) -> None:
    path = tmp_path / "bad.txt"
    path.write_bytes(b"\xff")
    assert text_io.read_text(path, errors="ignore") == ""


def test_read_text_rejects_utf8_bom(tmp_path: Path) -> None:
    path = tmp_path / "bom.txt"
    path.write_bytes(b"\xef\xbb\xbfhello")

    with pytest.raises(UnicodeDecodeError, match="UTF-8 BOM"):
        text_io.read_text(path)


def test_read_text_optional_rejects_utf8_bom(tmp_path: Path) -> None:
    path = tmp_path / "optional_bom.txt"
    path.write_bytes(b"\xef\xbb\xbfhello")

    with pytest.raises(UnicodeDecodeError, match="UTF-8 BOM"):
        text_io.read_text_optional(path)


def test_read_text_lines_rejects_utf8_bom(tmp_path: Path) -> None:
    path = tmp_path / "lines_bom.txt"
    path.write_bytes(b"\xef\xbb\xbfhello\n")

    with pytest.raises(UnicodeDecodeError, match="UTF-8 BOM"):
        text_io.read_text_lines(path)


def test_read_text_supports_text_resource_objects() -> None:
    class _Resource:
        @staticmethod
        def read_text(*, encoding: str) -> str:
            assert encoding == "utf-8"
            return "resource"

    assert text_io.read_text(_Resource()) == "resource"


@pytest.mark.parametrize("policy", [None, "ignore"])
def test_read_text_supports_text_resource_open_fallback(policy: str | None) -> None:
    class _Resource:
        @staticmethod
        def open(mode: str, *, encoding: str, errors: str | None = None) -> object:
            assert mode == "r"
            assert encoding == "utf-8"
            assert errors == policy
            return io.StringIO("fallback")

    assert text_io.read_text(_Resource(), errors=policy) == "fallback"


def test_read_text_requires_a_readable_resource() -> None:
    with pytest.raises(TypeError, match="path or readable text resource"):
        text_io.read_text(object())


def test_reject_utf8_bom_preserves_native_decode_error() -> None:
    with pytest.raises(UnicodeDecodeError, match="UTF-8 BOM") as raised:
        text_io.reject_utf8_bom("\ufeffcontent")
    assert raised.value.object == b"\xef\xbb\xbf"
    assert raised.value.reason == "UTF-8 BOM is not allowed"


def test_read_text_optional_existing(tmp_path: Path) -> None:
    path = tmp_path / "optional.txt"
    path.write_bytes(b"\xff")
    assert text_io.read_text_optional(path, errors="ignore", default="fallback") == ""


def test_open_text_reads_and_writes(tmp_path: Path) -> None:
    path = tmp_path / "open.txt"
    with text_io.open_text(path, mode="w", ensure_parent=True) as handle:
        handle.write("hello\n")
    with text_io.open_text(path) as handle:
        assert handle.read() == "hello\n"


def test_open_text_rejects_binary_mode(tmp_path: Path) -> None:
    path = tmp_path / "open.bin"
    with pytest.raises(ValueError):
        text_io.open_text(path, mode="wb")


def test_open_text_rejects_utf8_bom_during_iteration(tmp_path: Path) -> None:
    path = tmp_path / "open_bom.txt"
    path.write_bytes(b"\xef\xbb\xbfhello\n")

    with (
        text_io.open_text(path) as handle,
        pytest.raises(
            UnicodeDecodeError,
            match="UTF-8 BOM",
        ),
    ):
        next(handle)


@pytest.mark.parametrize("existing", [None, b"preserve original bytes"])
def test_write_text_rejects_utf8_bom_without_filesystem_effects(
    tmp_path: Path, existing: bytes | None
) -> None:
    path = tmp_path / "nested" / "write_bom.txt"
    if existing is not None:
        path.parent.mkdir()
        path.write_bytes(existing)

    with pytest.raises(UnicodeDecodeError, match="UTF-8 BOM"):
        text_io.write_text(path, "\ufeffhello", ensure_parent=True)

    if existing is None:
        assert not path.parent.exists()
    else:
        assert path.read_bytes() == existing


def test_open_text_preserves_incremental_handle_contract(tmp_path: Path) -> None:
    path = tmp_path / "incremental.txt"
    with text_io.open_text(path, mode="w+") as handle:
        handle.write("")
        handle.writelines(["", "alpha\n", "beta\n"])
        handle.write("\ufeffbody")
        assert handle.closed is False
        assert handle.seek(0) == 0
        assert handle.read(0) == ""
        assert handle.readline() == "alpha\n"
        assert handle.readlines() == ["beta\n", "\ufeffbody"]
        handle.seek(0)
        assert handle.readlines() == ["alpha\n", "beta\n", "\ufeffbody"]
        assert handle.readlines() == []
        handle.seek(0)
        assert list(handle) == ["alpha\n", "beta\n", "\ufeffbody"]
    assert handle.closed is True


@pytest.mark.parametrize("method", ["read", "readline", "readlines", "__next__"])
def test_open_text_preserves_body_bom_after_seek(tmp_path: Path, method: str) -> None:
    path = tmp_path / "body-bom.txt"
    path.write_bytes(b"prefix\xef\xbb\xbfbody\n")
    with text_io.open_text(path) as handle:
        assert handle.seek(6) == 6
        expected = ["\ufeffbody\n"] if method == "readlines" else "\ufeffbody\n"
        assert getattr(handle, method)() == expected


def test_open_text_rejects_bom_after_seek_and_empty_write(tmp_path: Path) -> None:
    path = tmp_path / "seek.txt"
    with text_io.open_text(path, mode="w+") as handle:
        handle.writelines([])
        with pytest.raises(UnicodeDecodeError, match="UTF-8 BOM"):
            handle.writelines(["", "\ufeffbad"])
        handle.write("retained")
        handle.seek(0)
        with pytest.raises(UnicodeDecodeError, match="UTF-8 BOM"):
            handle.write("\ufeffbad")
        assert handle.read() == "retained"


@pytest.mark.parametrize("method", ["readline", "readlines"])
def test_open_text_rejects_bom_in_line_readers(tmp_path: Path, method: str) -> None:
    path = tmp_path / "line-bom.txt"
    path.write_bytes(b"\xef\xbb\xbfcontent\n")
    with (
        text_io.open_text(path) as handle,
        pytest.raises(UnicodeDecodeError, match="UTF-8 BOM"),
    ):
        getattr(handle, method)()


def test_write_text_preserves_explicit_non_utf8_encoding(tmp_path: Path) -> None:
    path = tmp_path / "utf16.txt"
    text_io.write_text(path, "\ufeffcontent", encoding="utf-16-le")
    assert path.read_bytes() == b"\xff\xfec\x00o\x00n\x00t\x00e\x00n\x00t\x00"
    with text_io.open_text(path, encoding="utf-16-le") as handle:
        assert handle.read() == "\ufeffcontent"


def test_read_lines(tmp_path: Path) -> None:
    path = tmp_path / "lines.txt"
    text_io.write_text(path, "a\nb\n", ensure_parent=True)
    assert text_io.read_lines(path) == ["a", "b"]


def test_read_lines_with_keepends(tmp_path: Path) -> None:
    path = tmp_path / "lines.txt"
    text_io.write_text(path, "a\nb\n", ensure_parent=True)
    assert text_io.read_lines(path, keepends=True) == ["a\n", "b\n"]


def test_read_text_lines(tmp_path: Path) -> None:
    path = tmp_path / "lines.txt"
    text_io.write_text(path, "a\nb\n", ensure_parent=True)
    assert text_io.read_text_lines(path) == ("a\nb\n", ["a", "b"])


def test_read_text_lines_with_keepends(tmp_path: Path) -> None:
    path = tmp_path / "lines.txt"
    text_io.write_text(path, "a\nb\n", ensure_parent=True)
    assert text_io.read_text_lines(path, keepends=True) == ("a\nb\n", ["a\n", "b\n"])


def test_normalize_windows_long_path_skips_resolve_for_short_absolute_path(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    path = Path(Path.cwd().anchor) / "note.txt"
    assert path.is_absolute()
    assert len(str(path)) < windows_paths.WINDOWS_LONG_PATH_THRESHOLD
    calls = []

    def _unexpected_resolve(self: Path, *args: object, **kwargs: object) -> NoReturn:
        calls.append(str(self))
        raise AssertionError("resolve should not be called for absolute short paths")

    monkeypatch.setattr(windows_paths.os, "name", "nt")
    monkeypatch.setattr(type(path), "resolve", _unexpected_resolve)

    assert windows_paths.normalize_windows_long_path(path) == path
    assert calls == []
