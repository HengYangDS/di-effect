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
    path = tmp_path / 'note.txt'
    text_io.write_text(path, 'hello', ensure_parent=True)
    assert text_io.read_text(path) == 'hello'


def test_read_text_optional(tmp_path: Path) -> None:
    missing = tmp_path / 'missing.txt'
    assert text_io.read_text_optional(missing, default='fallback') == 'fallback'


def test_write_text_creates_parent(tmp_path: Path) -> None:
    nested = tmp_path / 'a' / 'b' / 'c.txt'
    text_io.write_text(nested, 'data', ensure_parent=True)
    assert nested.read_text(encoding='utf-8') == 'data'


def test_read_text_with_errors(tmp_path: Path) -> None:
    path = tmp_path / 'bad.txt'
    path.write_bytes(b'\xff')
    assert text_io.read_text(path, errors='ignore') == ''


def test_read_text_rejects_utf8_bom(tmp_path: Path) -> None:
    path = tmp_path / 'bom.txt'
    path.write_bytes(b'\xef\xbb\xbfhello')

    with pytest.raises(UnicodeDecodeError, match='UTF-8 BOM'):
        text_io.read_text(path)


def test_read_text_optional_rejects_utf8_bom(tmp_path: Path) -> None:
    path = tmp_path / 'optional_bom.txt'
    path.write_bytes(b'\xef\xbb\xbfhello')

    with pytest.raises(UnicodeDecodeError, match='UTF-8 BOM'):
        text_io.read_text_optional(path)


def test_read_text_lines_rejects_utf8_bom(tmp_path: Path) -> None:
    path = tmp_path / 'lines_bom.txt'
    path.write_bytes(b'\xef\xbb\xbfhello\n')

    with pytest.raises(UnicodeDecodeError, match='UTF-8 BOM'):
        text_io.read_text_lines(path)


def test_read_text_supports_text_resource_objects() -> None:
    class _Resource:
        @staticmethod
        def read_text(*, encoding: str) -> str:
            assert encoding == 'utf-8'
            return 'resource'

    assert text_io.read_text(_Resource()) == 'resource'


def test_read_text_supports_text_resource_open_fallback() -> None:
    class _Resource:
        @staticmethod
        def open(mode: str, *, encoding: str, errors: str | None = None) -> object:
            assert mode == 'r'
            assert encoding == 'utf-8'
            assert errors == 'ignore'
            return io.StringIO('fallback')

    assert text_io.read_text(_Resource(), errors='ignore') == 'fallback'


def test_read_text_optional_existing(tmp_path: Path) -> None:
    path = tmp_path / 'optional.txt'
    path.write_bytes(b'\xff')
    assert text_io.read_text_optional(path, errors='ignore', default='fallback') == ''


def test_open_text_reads_and_writes(tmp_path: Path) -> None:
    path = tmp_path / 'open.txt'
    with text_io.open_text(path, mode='w', ensure_parent=True) as handle:
        handle.write('hello\n')
    with text_io.open_text(path) as handle:
        assert handle.read() == 'hello\n'


def test_open_text_rejects_binary_mode(tmp_path: Path) -> None:
    path = tmp_path / 'open.bin'
    with pytest.raises(ValueError):
        text_io.open_text(path, mode='wb')


def test_open_text_rejects_utf8_bom_during_iteration(tmp_path: Path) -> None:
    path = tmp_path / 'open_bom.txt'
    path.write_bytes(b'\xef\xbb\xbfhello\n')

    with (
        text_io.open_text(path) as handle,
        pytest.raises(
            UnicodeDecodeError,
            match='UTF-8 BOM',
        ),
    ):
        next(handle)


def test_write_text_rejects_utf8_bom(tmp_path: Path) -> None:
    path = tmp_path / 'write_bom.txt'

    with pytest.raises(UnicodeDecodeError, match='UTF-8 BOM'):
        text_io.write_text(path, '\ufeffhello', ensure_parent=True)


def test_read_lines(tmp_path: Path) -> None:
    path = tmp_path / 'lines.txt'
    text_io.write_text(path, 'a\nb\n', ensure_parent=True)
    assert text_io.read_lines(path) == ['a', 'b']


def test_read_lines_with_keepends(tmp_path: Path) -> None:
    path = tmp_path / 'lines.txt'
    text_io.write_text(path, 'a\nb\n', ensure_parent=True)
    assert text_io.read_lines(path, keepends=True) == ['a\n', 'b\n']


def test_read_text_lines(tmp_path: Path) -> None:
    path = tmp_path / 'lines.txt'
    text_io.write_text(path, 'a\nb\n', ensure_parent=True)
    assert text_io.read_text_lines(path) == ('a\nb\n', ['a', 'b'])


def test_read_text_lines_with_keepends(tmp_path: Path) -> None:
    path = tmp_path / 'lines.txt'
    text_io.write_text(path, 'a\nb\n', ensure_parent=True)
    assert text_io.read_text_lines(path, keepends=True) == ('a\nb\n', ['a\n', 'b\n'])


def test_normalize_windows_long_path_skips_resolve_for_short_absolute_path(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    path = (tmp_path / 'note.txt').resolve()
    calls = []

    def _unexpected_resolve(self: Path, *args: object, **kwargs: object) -> NoReturn:
        calls.append(str(self))
        raise AssertionError('resolve should not be called for absolute short paths')

    monkeypatch.setattr(windows_paths.os, 'name', 'nt')
    monkeypatch.setattr(type(path), 'resolve', _unexpected_resolve)

    assert windows_paths.normalize_windows_long_path(path) == path
    assert calls == []
